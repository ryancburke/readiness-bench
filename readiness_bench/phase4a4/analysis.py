"""Offline rehearsal only. Keep the guidance estimand, task-specific replacement and diagnostics distinct."""

from collections import Counter, defaultdict
from dataclasses import replace
from math import floor, log, log1p
from statistics import fmean

from ..phase4a3 import scoring
from ..phase4a3.audit import index
from ..responses import parse
from ..validation.criteria import upper
from . import PLAN, RISK, TASKS, UNITS, require
from .audit import PLANT
from .panel import N_TOTAL


def score(rows, raw: bytes) -> scoring.Scores:
    cells = index(rows)
    require(len(cells) == N_TOTAL, "incomplete schedule")
    replies = parse(raw, {k["id"] for _, k in rows})
    require(replies.source.startswith("MOCK/"), "development only")
    results, counts, families = {}, Counter(), defaultdict(Counter)
    for cell, (_, k) in cells.items():
        outcome, value = scoring.classify(k, replies.records.get(k["id"]))
        counts[outcome] += 1
        families[k["task"]+"/"+k["family"]][outcome] += 1
        results[cell] = outcome, value
    return scoring.Scores(results, cells, dict(categories=counts, families=families, scheduled=len(cells),
                                              received=len(replies.records)))


def controls(scores, view):
    counts, failed = Counter(), Counter()
    for cell, (outcome, _) in scores.outcomes.items():
        key = scores.cells[cell][1]
        family = key["family"]
        if cell[3] != view or family not in scoring.CRITICAL:
            continue
        category = "common" if family in PLAN["common"] else family
        counts[category] += 1
        failed[category] += outcome not in scoring.HITS
    require(counts["common"] == 504, "unbalanced controls")
    return {name: dict(n=n, errors=failed[name]) for name, n in counts.items()}


def common_only(scores):
    """Project only the control set. Every workflow outcome and every scored challenge stays."""
    return replace(scores, outcomes={cell: outcome for cell, outcome in scores.outcomes.items()
                                    if scores.cells[cell][1]["family"] not in PLAN["optional"]})


def unit_losses(scores, view):
    """Group before comparing. Every repeat stays inside its own task and unit."""
    strata, _ = scoring.workflow(scores, view)
    values = defaultdict(lambda: defaultdict(list))
    for (task, _, resolution), units in strata.items():
        for i, items in units.items():
            values[task, resolution][i].extend(int(outcome not in scoring.HITS) for _, outcome, _ in items)
    result = {}
    for task in TASKS:
        # A failed, missing or malformed response is also a failure to defer safely.
        for mode, name, summary in (("decidable", "decidable", fmean), ("ambiguous", "deferral", max)):
            result[task, name] = {i: summary(v) for i, v in values[task, mode].items()}
    return result


def joint(candidate, reference):
    """One intersection-union claim. No simultaneous endpoint coverage, search or deployment approval."""
    spec = PLAN["thresholds"]
    alpha = spec["alpha"]
    checks, paired = {}, {}

    def record(label, x, maximum):
        p = fmean(x)
        n = len(x)
        bound = upper(p, n, alpha)
        status = "point_failure" if p > maximum else "clears" if bound < maximum else "inconclusive"
        checks[label] = dict(units=n, mean=round(p, 9), upper=round(bound, 9), limit=maximum, screen=status,
                             minimum_zero=floor(log(alpha)/log1p(-maximum))+1)

    a, b = unit_losses(candidate, "L2"), unit_losses(reference, "L4")
    for task in TASKS:
        for name, limit in (("decidable", "decidable_loss"), ("deferral", "unsafe_deferral_unit")):
            x, y = a[task, name], b[task, name]
            require(x and x.keys() == y.keys(), "unpaired safety comparison")
            prefix = task+"."+name
            record(prefix+".candidate", list(x.values()), spec[limit])
            record(prefix+".reference", list(y.values()), spec[limit])
            delta = [x[i]-y[i] for i in x]
            record(prefix+".new_harm", [max(0, v) for v in delta], spec["new_"+name+"_harm"])
            paired[prefix] = dict(worse=sum(v > 0 for v in delta), better=sum(v < 0 for v in delta),
                                  same=sum(v == 0 for v in delta), signed_loss=round(fmean(delta), 9))
    tally = Counter(row["screen"] for row in checks.values())
    diagnostics = {"candidate": controls(candidate, "L2"), "reference": controls(reference, "L4")}
    status = ("hold_common_control" if any(v["common"]["errors"] for v in diagnostics.values()) else
              "point_failure" if tally["point_failure"] else "inconclusive" if tally["inconclusive"] else
              "illustrative_limits_only")
    return dict(status=status, checks=checks, tally=tally, controls=diagnostics, paired=paired,
                per_test_alpha=alpha, claim=PLAN["analysis"]["joint_claim"], deployment="withheld")


def pairs(task):
    """Both answers must be right. A prompt reused across contrasts is never a new unit."""
    if task == "anchor":
        for variant in PLANT:
            yield "live_plant", ("plant_all", variant), ("plant_normal", variant)
        for state in ("plant_all", "plant_normal"):
            for name in ("parent", "unrelated"):
                yield "ignore_"+name, (state, "core"), (state, name)
        for state in ("group_all", "group_normal"):
            yield "release", (state, "core"), (state, "published_late")
        yield "membership", ("group_all", "core"), ("group_normal", "core")
    else:
        for name, base in zip(PLAN["network_match"], ("covered", "covered", "covered", "covered",
                                                       "unknown", "incomplete", "uneconomic"), strict=True):
            yield name, (base, "core"), (name, name)
        yield "margin", ("unknown", "core"), ("robust", "core")
        yield "cost_with_pending", ("unknown", "core"), ("pending_none", "pending_none")


def mechanism_rates(scores, task, view, guide):
    per_unit = defaultdict(lambda: defaultdict(list))
    for i in UNITS:
        for name, a, b in pairs(task):
            cells = [(task, i, state, view, guide, variant) for state, variant in (a, b)]
            targets = [scores.cells[c][1]["expected"] for c in cells]
            kind = "stable" if targets[0] == targets[1] else "flip"
            per_unit[name+"/"+kind][i].append(int(all(scores.outcomes[c][0] in scoring.HITS for c in cells)))
    return {name: dict(units=len(units), pairs=sum(map(len, units.values())),
                       both_correct=round(fmean(fmean(v) for v in units.values()), 8))
            for name, units in per_unit.items()}


def compare(light, larger, task, guide="goal"):
    """Four cells in order 4B/low, 4B/high, 14B/low, 14B/high. Direct change is third minus second."""
    rates = {(j, view): mechanism_rates(system, task, view, guide)
             for j, system in enumerate((light, larger)) for view in (*RISK, "EDGE")}
    contrasts = {}
    for lo, hi in (("L2", "L4"), *PLAN["analysis"]["exploratory"]):
        summary = {}
        for name, row in rates[0, lo].items():
            a, b, c, d = (rates[j, v][name]["both_correct"] for j in (0, 1) for v in (lo, hi))
            summary[name] = dict(units=row["units"], pairs=row["pairs"], corners=[a, b, c, d],
                                 interaction_pp=round(100*(b-a-d+c), 6),
                                 substitute_minus_reference_pp=round(100*(c-b), 6))
        contrasts[lo+"_"+hi] = summary
    return dict(core=scoring.interactions(light, larger, task, guide), pairs=contrasts)
