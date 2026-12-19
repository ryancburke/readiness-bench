"""Exercise the proposed estimands on explicitly synthetic records only."""

import json
from collections import Counter, defaultdict
from itertools import product
from random import Random
from statistics import fmean

from ..artifacts import jsonl
from ..phase4a.domain import FLIP, ABSTAIN
from ..phase4a1.scoring import outcome
from ..responses import parse
from ..scoring import CORRECT, INCOMPLETE
from . import BLOCKS, GUIDES, PLAN, STATES, SUPPLIED, VIEWS, require
from .audit import index

INVALID = (*INCOMPLETE, "invalid")
HIT = (*CORRECT, "correct")
PRIMARY = tuple(PLAN["primary"]["views"])


def simulate(rows, fault="none"):
    """Deliberately corrupt a copy of the MOCK oracle. Never treat as observed responses."""
    allowed = ("none", "never_defer", "reinterpret", "priority", "guidance", "mixed")
    require(fault in allowed, "unknown test injection")
    records = []
    for i, (_, key) in enumerate(rows):
        answer = key["expected"]
        row = dict(id=key["id"], source="MOCK/oracle")
        if fault == "reinterpret" and key["variant"] == "reinterpret":
            answer = FLIP[answer]
        if fault == "never_defer" and answer == ABSTAIN:
            answer = key["worlds"][0]["choice"]
        if fault == "priority" and key["state"].startswith("plant") and key["family"] == "matched":
            answer = ABSTAIN if key["reversal"] else answer
        if fault == "guidance" and key["family"] == "matched" and key["state"] in SUPPLIED:
            if key["guidance"] == "goal" and key["view"] in PRIMARY:
                answer = FLIP[answer]
        if fault == "mixed":
            if i % 13 == 0:
                continue
            if i % 13 == 1:
                records.append(dict(row, error="synthetic failure"))
                continue
            if i % 13 == 2:
                answer = "not a label"
        records.append(dict(row, response=json.dumps(answer) if isinstance(answer, list) else answer))
    return jsonl(records)


class Scores:
    def __init__(self, rows, raw):
        ids = {k["id"] for _, k in rows}
        require(len(ids) == len(rows) == 6544, "incomplete or duplicate schedule")
        parsed = parse(raw, ids)
        require(parsed.source.startswith("MOCK/"), "rehearsal accepts only MOCK data")
        self.cells, self.sites, self.evaluated = {}, {}, {}
        grouped, per_site, by_variant = defaultdict(Counter), defaultdict(list), defaultdict(Counter)
        self.issue_ids = defaultdict(list)
        for (_, k) in rows:
            site, ident = k["site"], k["id"]
            self.sites[site] = k["block"], k["reversal"]
            result, response = outcome(k, parsed.records.get(ident))
            self.evaluated[ident] = (result, response)
            if result in INVALID:
                self.issue_ids[result].append(ident)
            grouped[k["family"]][result] += 1
            by_variant[k["variant"]][result] += 1
            per_site[site].append(result)
            if k["family"] == "matched":
                self.cells[site, k["state"], k["view"], k["guidance"]] = result
        require(set(self.cells) == set(product(range(1, 49), STATES, VIEWS, GUIDES)), "unpaired core")
        self.report = dict(scheduled=len(rows), received=len(parsed.records), by_family=grouped,
                           by_variant=by_variant, all_scheduled_correct_factories=sum(
                               all(r in HIT for r in outcomes) for outcomes in per_site.values()),
                           all_core_correct_factories=sum(all(self.ok(s, *cell) for cell in
                               product(STATES, VIEWS, GUIDES)) for s in self.sites))

    def ok(self, site, state, view, guide):
        return int(self.cells[site, state, view, guide] in CORRECT)

    def contrast(self, site, left, right, exclude=()):
        """Right minus left on exactly the same supplied-policy cells."""
        pairs = [(self.cells[site, s, *left], self.cells[site, s, *right]) for s in SUPPLIED]
        return [(int(a in CORRECT), int(b in CORRECT)) for a, b in pairs if a not in exclude and b not in exclude]


def primary(first, second, sites, exclude=()):
    """Average available policies within view, then views within site. Require all four responses."""
    values, pairs = {}, 0
    for site in sites:
        matched = []
        for v in PRIMARY:
            data = []
            for state in SUPPLIED:
                r = [m.cells[site, state, v, g] for m in (first, second) for g in GUIDES]
                if not any(x in exclude for x in r):
                    data.append([int(x in HIT) for x in r])
                    pairs += 1
            if data:
                matched.append(tuple(map(fmean, zip(*data, strict=True))))
        if matched:
            values[site] = tuple(map(fmean, zip(*matched, strict=True)))
    effects = {s: 100*((b-a)-(d-c)) for s, (a, b, c, d) in values.items()}
    means = [round(100*fmean(c), 6) for c in zip(*values.values(), strict=True)]
    return dict(sites=len(values), paired_cells=pairs, interaction_pp=round(fmean(effects.values()), 6)
                if effects else None, goal_steps_pct_each=means), effects


def bootstrap(effects, labels):
    """The same resampling indices apply across all four observations in each contrast."""
    rng = Random(PLAN["bootstrap_seed"])
    strata = defaultdict(list)
    for s, value in sorted(effects.items()):
        strata[labels[s]].append(value)
    n = PLAN["bootstrap_draws"]
    estimates = sorted(fmean(x for vals in strata.values() for x in rng.choices(vals, k=len(vals)))
                       for _ in range(n))
    return dict(limits_pp=[round(estimates[n//40-1], 6), round(estimates[39*n//40-1], 6)],
                degenerate=estimates[0] == estimates[-1], draws=n)


def readiness(first, second, sites):
    """Supplied-policy gains. Graph minus edge uses the same sign as the graph investment."""
    contrasts = [(v, w) for v, w in zip(VIEWS[:5], VIEWS[1:6], strict=True)]+[("EDGE", "L5")]
    table = {}
    for (v, w), g in product(contrasts, GUIDES):
        arms, effects = [], []
        for score in (first, second):
            pairs = {s: score.contrast(s, (v, g), (w, g)) for s in sites}
            diffs = {s: 100*fmean(b-a for a, b in p) for s, p in pairs.items()}
            effects.append(diffs)
            start = 100*fmean(fmean(a for a, _ in p) for p in pairs.values())
            arms.append(dict(start_pct=round(start, 6), headroom_pp=round(100-start, 6),
                             gain_pp=round(fmean(diffs.values()), 6),
                             gains=sum(b > a for p in pairs.values() for a, b in p),
                             losses=sum(b < a for p in pairs.values() for a, b in p)))
        change = {s: effects[0][s]-effects[1][s] for s in sites}
        table[w+"-"+v+"."+g] = dict(arms=arms, interaction_pp=round(fmean(change.values()), 6),
                                     exploratory=bootstrap(change, first.sites))
    return table


def compare(first, second):
    require(first.sites == second.sites, "different samples")
    report = {}
    for group in ("pooled", *BLOCKS):
        sites = sorted(s for s, (b, _) in first.sites.items() if group in ("pooled", b))
        main, effects = primary(first, second, sites)
        report[group] = dict(all_scheduled=main, exploratory=bootstrap(effects, first.sites),
                             completed=primary(first, second, sites, INCOMPLETE)[0],
                             valid_only=primary(first, second, sites, INVALID)[0],
                             readiness=readiness(first, second, sites))
    return report


def links(rows, scores):
    """Distinguish paired correctness from merely giving the same physical response."""
    records = index(rows)
    totals = defaultdict(Counter)
    for (site, state, view, guide, variant), (_, right) in records.items():
        anchors = []
        if right["family"] in ("control", "service"):
            anchors.append((variant, state, "core"))
        if variant in ("east", "west"):
            anchors.append(("repair_"+variant, state, "pending"))
        if variant == "core" and state.startswith("plant"):
            anchors.append(("priority", "group_conflict", "core"))
        if variant == "core" and state in SUPPLIED[:2]:
            anchors.append(("restore", "missing", "core"))
        for name, origin, before in anchors:
            left = records[site, origin, view, guide, before][1]
            change = left["expected"] != right["expected"]
            strata = totals[name+(".changed" if change else ".stable")]
            a, x = scores.evaluated[left["id"]]
            b, y = scores.evaluated[right["id"]]
            strata["pairs"] += 1
            strata["both_correct"] += a in HIT and b in HIT
            strata["both_valid"] += x is not None and y is not None
            if x is not None and y is not None:
                strata["same_physical_reply"] += x == (FLIP[y] if variant == "entity" else y)
            strata["left_"+a] += 1
            strata["right_"+b] += 1
    return totals


def rehearse(rows):
    scores = {name: Scores(rows, simulate(rows, name)) for name in
              ("none", "never_defer", "reinterpret", "priority", "guidance", "mixed")}
    control = scores["none"]
    require(control.report["all_scheduled_correct_factories"] == 48, "oracle error")
    require(scores["reinterpret"].report["all_scheduled_correct_factories"] == 40
            and scores["reinterpret"].report["all_core_correct_factories"] == 48,
            "reinterpretation must affect the full check")
    require(scores["never_defer"].report["by_family"]["matched"]["unsupported_choice"] == 672,
            "lost deferral")
    require(scores["priority"].report["by_family"]["matched"]["unnecessary_abstention"] == 672,
            "plant priority shortcut escaped")
    require(set(scores["mixed"].issue_ids) == set(INVALID), "missing failure categories")
    comparison = compare(scores["guidance"], control)
    require(comparison["pooled"]["all_scheduled"]["interaction_pp"] == 100, "interaction sign")
    return dict(purpose="MOCK software checks only, no model responses", model_calls=0,
                injected={name: score.report for name, score in scores.items()},
                paired_checks={n: links(rows, scores[n]) for n in ("none", "priority", "reinterpret")},
                injected_guidance_vs_oracle=comparison, selective_completion_vs_oracle={
                    name: primary(scores["mixed"], control, sorted(control.sites), drop)[0]
                    for name, drop in (("all", ()), ("completed", INCOMPLETE), ("valid", INVALID))})
