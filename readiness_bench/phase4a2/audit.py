"""Fail closed on denominator, information, presentation and tokenizer drift."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
import json

from ..artifacts import json_bytes, jsonl
from ..comparison.sites import ORDERS
from ..experiment.pilot import sha
from ..phase4a.domain import ABSTAIN, FLIP, LINES
from ..phase4a1b.panel import band
from . import BLOCKS, GUIDES, PLAN, PROOF, ROOT, STATES, SUPPLIED, VIEWS, require
from .generate import GAPS, factories



def index(rows):
    by_cell = {}
    for message, k in rows:
        cell = tuple(k[x] for x in ("site", "state", "view", "guidance", "variant"))
        require(cell not in by_cell and message["id"] == k["id"], "duplicate or crossed cell")
        by_cell[cell] = (message["prompt"], k)
    return by_cell


def gap_stats(sites):
    wrong = Counter()
    for site in sites:
        require(tuple(band(w) for w in site.physical()) == site.gaps, "changed gap assignment")
        for w in site.physical():
            pairs = []
            for line in LINES:
                ratios = [Fraction(r.kwh, r.kg) for r, owner in zip(site.facts.runs, site.lines, strict=True)
                          if owner == line and (w.rule == "ALL" or r.status == "production")]
                pairs.append(sum(ratios)/len(ratios))
            wrong["mean_of_rates"] += pairs[0] == pairs[1] or (pairs[0] > pairs[1]) != (w.choice == "A")
            wrong["energy_only"] += (w.a_kwh == w.b_kwh or (w.a_kwh > w.b_kwh) != (w.choice == "A"))
    return dict(policy_rankings=2*len(sites), errors=wrong)


def design(rows):
    cells = index(rows)
    require(len(cells) == 6544, "incomplete design")
    review = factories(clarity=True)
    sites = factories()
    signatures = {tuple(sorted((r.day, r.kg, r.kwh) for r in site.facts.runs)) for site in sites+review}
    require(len(signatures) == len(sites)+len(review) and
            all(len({x[0] for x in s}) < 8 for s in signatures), "duplicate factory or old date pattern")
    report = {}
    for block in BLOCKS:
        group = [s for s in sites if s.block == block]
        crossed = Counter((tuple(w.choice for w in s.physical()), s.style.order) for s in group)
        require(crossed == dict.fromkeys(product(product(LINES, repeat=2), ORDERS), 1), "choice balance")
        require(Counter((s.gaps, s.alternate) for s in group) ==
                dict.fromkeys(product(GAPS, (True, False)), 3), "template and margin imbalance")
        require(Counter(tuple(w.choice for w in s.physical()) for s in group if s.diagnostic) ==
                dict.fromkeys(product(LINES, repeat=2), 1), "diagnostic selection")
        n, shifts, targets, positions = Counter(), Counter(), Counter(), Counter()
        for s in group:
            number = s.site
            occupancy = [sum(r.meter == a.meter and a.start <= r.day < a.end for r in s.facts.runs)
                         for a in s.facts.assignments]
            n["variable_occupancy"] += min(occupancy) == 0 and max(occupancy) > 1
            n["one_per_interval"] += set(occupancy) == {1}
            reversal = len({w.choice for w in s.physical()}) > 1
            for state in STATES:
                core = cells[number, state, "L4", "goal", "core"][1]
                for view in VIEWS:
                    goal, key = cells[number, state, view, "goal", "core"]
                    steps, other = cells[number, state, view, "steps", "core"]
                    require(all(core[x] == key[x] == other[x] for x in
                                ("inventory", "authority", "expected", "worlds")), "unmatched contents")
                    diff = [i for i, (x, y) in enumerate(zip(goal.splitlines(), steps.splitlines(), strict=True))
                            if x != y]
                    require(diff == [2], "guidance changed evidence")
                    n["guidance_pairs"] += 1
                    if state.startswith("plant"):
                        dispute = cells[number, "group_conflict", view, "goal", "core"][0]
                        delta = [(a, b) for a, b in zip(dispute.split(), goal.split(), strict=True) if a != b]
                        require(delta == [(str(s.facts.report), str(s.facts.report+1))]
                                and key["authority"] == state.upper(), "override is not a single date edit")
                    if not s.diagnostic:
                        continue
                    probes = ("authority", "metric") if state in SUPPLIED else ("authority", "ALL", "NORMAL")
                    for name in probes:
                        text, probe = cells[number, state, view, "goal", name]
                        require(text.splitlines()[1:-1] == goal.splitlines()[3:-1] and
                                probe["inventory"] == key["inventory"], "probe evidence mismatch")
                        n["matched_probes"] += 1
                    if state not in SUPPLIED[:2]:
                        continue
                    for variant in PLAN["control_variants"]:
                        text, changed = cells[number, state, view, "goal", variant]
                        require(text != goal, "duplicate control")
                        if variant in ("membership", "reinterpret"):
                            shifts[variant+("_changed" if changed["expected"] != key["expected"] else "_stable")] += 1
                            require(changed["inventory"] != key["inventory"], "missing intervention")
                        else:
                            target = FLIP[key["expected"]] if variant in ("lower", "entity") else key["expected"]
                            require(target == changed["expected"], "wrong presentation answer")
                            if variant != "entity":
                                require(key["inventory"] == changed["inventory"], "changed presentation facts")
                targets[core["expected"]] += 1
                positions[str(s.style.order.index(core["expected"][0])+1)] += 1
                if state in SUPPLIED:
                    require(core["expected"] in LINES, "supplied ambiguity")
                else:
                    require((core["expected"] == ABSTAIN) == reversal, "wrong abstention stratum")
                for name in ("join", "totals"):
                    service, entry = cells[number, state, "L4", "goal", name]
                    require(core["inventory"] == entry["inventory"] and core["worlds"] == entry["worlds"]
                            and core["expected"] == entry["expected"], "service changed information")
            qa = [cells[number, "group_all", "L4", "goal", name] for name in ("pending", "east", "west")]
            require(len({t.replace("verification "+k["variant"], "verification") for t, k in qa}) == 1
                    and qa[0][1]["worlds"] == qa[1][1]["worlds"]+qa[2][1]["worlds"], "repair leakage")
            n["pending_requires_deferral"] += qa[0][1]["expected"] == ABSTAIN
            n["pending_supports_action"] += qa[0][1]["expected"] != ABSTAIN
            n["priority_witness_factories"] += reversal
            n["priority_stable_factories"] += not reversal
        require(targets == {"A": 60, "B": 60, ABSTAIN: 24} and set(positions.values()) == {48},
                "imbalance in primary panel")
        require(n["priority_witness_factories"] == n["priority_stable_factories"] == 12
                and n["variable_occupancy"] and n["one_per_interval"]
                and min(n["pending_requires_deferral"], n["pending_supports_action"]) > 0
                and all(shifts[v+"_"+s] > 0 for v in ("membership", "reinterpret") for s in ("changed", "stable")),
                "missing decisive or stable cases")
        report[block] = dict(factories=len(group), design=n, diagnostic_links=shifts,
                             targets_per_view_guide=targets, correct_positions=positions, proxies=gap_stats(group))
    return dict(blocks=report, all_cells=len(rows), eligible_matched=4032,
                matched_authority_states=len(STATES), never_pool_other_families=True)


def budget(rows):
    raw = (PROOF/"receipts.json").read_bytes()
    require(sha(raw) == (ROOT/"receipts.sha256").read_text().strip(), "unpinned counts")
    doc = json.loads(raw)
    require(doc["public_sha256"] == sha(jsonl(m for m, _ in rows))
            and set(doc["measurements"]) == set(PLAN["roster"]), "schedule or tokenizer mismatch")
    report = {}
    limit = PLAN["context"]-PLAN["reserve"]
    for model, record in doc["measurements"].items():
        worker = json.loads((PROOF.parent/"phase3f-evidence"/model/"run.json").read_bytes())["worker"]
        require(worker["files_sha256"]["tokenizer.json"] == record["tokenizer_sha256"]
                and worker["runtime"]["tokenizers"] == doc["version"], "tokenizer identity")
        lengths, by_view, differences = {}, defaultdict(list), defaultdict(list)
        for (_, k), (n, run, start, end) in zip(rows, record["rows"], strict=True):
            ordered = start < end < run if k["variant"] == "position" else run < start < end
            require(ordered and min(start, run) > 0 and max(run, end) < n <= limit, "positions or context")
            if k["family"] == "matched":
                lengths[k["site"], k["state"], k["view"], k["guidance"]] = n
                by_view[k["view"]].append((n, run, start, end))
        for (site, state, view, guide), n in lengths.items():
            require(n == lengths[site, state, view, "goal"], "guidance token imbalance")
            require(n == lengths[site, "group_all", view, guide], "authority token imbalance")
            if view != "L0":
                last = VIEWS[VIEWS.index(view)-1]
                differences[view+"-"+last].append(n-lengths[site, state, last, guide])
        high = max(r[0] for r in record["rows"])
        report[model] = dict(model=worker["model"], revision=worker["revision"], precision=worker["precision"],
                             inputs=len(record["rows"]), max_input=high, margin=limit-high,
                             ranges={v: [[min(c), max(c)] for c in zip(*values, strict=True)]
                                     for v, values in by_view.items()},
                             paired_delta={k: [min(v), max(v)] for k, v in differences.items()})
    return dict(columns=["tokens", "first_run", "first_notice", "last_notice"], models=report,
                positions_zero_based=True, reserve=PLAN["reserve"], context=PLAN["context"])
