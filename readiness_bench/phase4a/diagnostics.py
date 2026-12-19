"""Development-only shortcut and balance audit. Never used to score a model."""

from collections import Counter
from fractions import Fraction
from itertools import product

from ..comparison.sites import ORDERS
from .domain import ABSTAIN, ALL, LINES, RULES
from .generate import PLAN, evidence


def proxies(data, world):
    # Give simple proxies the correct policy and join, then test their arithmetic shortcut.
    by_line = {line: [] for line in LINES}
    for r in data.runs:
        [line] = [a.line for a in data.assignments if a.meter == r.meter and a.start <= r.day < a.end]
        if world.rule == ALL or r.status == "production":
            by_line[line].append(r)

    def choose(key):
        a, b = [key(by_line[l]) for l in LINES]
        return ("A" if a > b else "B") if a != b else ABSTAIN

    return dict(first_assignment=data.assignments[0].line,
                total_kwh=choose(lambda rows: sum(r.kwh for r in rows)),
                max_kwh=choose(lambda rows: max(r.kwh for r in rows)),
                smallest_kg=choose(lambda rows: -sum(r.kg for r in rows)),
                mean_of_ratios=choose(lambda rows: sum(Fraction(r.kwh, r.kg) for r in rows) / len(rows)))


def audit_design(sites) -> dict:
    cells, strata, extra, paths = Counter(), Counter(), Counter(), Counter()
    hits = {r: Counter() for r in RULES}
    joint, notice = Counter(), Counter()
    valid_at_change, overrides = 0, 0
    for s in sites:
        a, n = s.truth
        group = "stable" if s.stable else "reversal"
        path = "direct" if s.direct else "inherited"
        first = s.base.assignments[0].line
        cells[s.order, a.choice, n.choice, first, path] += 1
        strata[f"{path}.{group}"] += 1
        if s.slot in PLAN["alternate_sites"]:
            extra[a.choice, n.choice, first, path] += 1
            paths[f"{path}.{group}"] += 1
        valid_at_change += any(r.day == x.start and x.start > 1 and r.meter == x.meter
                               for x in s.base.assignments for r in s.base.runs)
        versions = [evidence(s, state) for state in PLAN["states"]]
        for data in versions:
            if Counter(x.rule for x in data.notices) != {rule: 3 for rule in RULES}:
                raise ValueError("rule frequency shortcut")
            if [x._replace(scope="") for x in data.notices] != [
                    x._replace(scope="") for x in versions[0].notices]:
                raise ValueError("policy changes must affect scope alone")
        if sum(x != y for x, y in zip(versions[0].notices, versions[1].notices, strict=True)) != 2:
            raise ValueError("policy contrast requires two changed scope edges")
        successes = []
        for data, world in zip(versions[:2], s.truth, strict=True):
            guesses = proxies(data, world)
            guesses.update(fixed_A="A", fixed_B="B", always_all=a.choice, always_normal=n.choice,
                           first_option=ABSTAIN if s.order[0] == "I" else s.order[0])
            successful = set()
            for name, line in guesses.items():
                hits[world.rule][name] += int(line == world.choice)
                if line == world.choice:
                    successful.add(name)
            successes.append(successful)
            active = [r for r in data.notices if r.start <= data.report < r.end]
            for label, selection in (("first_notice", data.notices[0]), ("first_active", active[0]),
                                     ("last_active", active[-1]), ("latest_start", max(active, key=lambda x: x.start))):
                notice[label] += int(selection.rule == world.rule)
            overrides += s.direct and any(r.scope == data.parent and r.rule != world.rule for r in active)
        joint.update(successes[0] & successes[1])
    routes = ("direct", "inherited")
    if (len(sites) != PLAN["sites"] or cells != dict.fromkeys(product(ORDERS, LINES, LINES, LINES, routes), 1)
            or extra != dict.fromkeys(product(LINES, LINES, LINES, routes), 1)
            or sorted(strata.values()) != [24]*4 or sorted(paths.values()) != [4]*4
            or any((t["total_kwh"], t["smallest_kg"], t["mean_of_ratios"]) != (56, 56, 48)
                   for t in hits.values()) or overrides != 48 or valid_at_change != 96):
        raise ValueError("unbalanced factory plan")
    return dict(sites=len(sites), strata=dict(strata), alternate_strata=dict(paths),
                boundary_events_at_sites=valid_at_change, opposed_fallback_decisions=overrides,
                supplied_correct_of_96={k: dict(v) for k, v in hits.items()},
                both_correct_of_96={k: joint[k] for k in hits[ALL]}, policy_lookup_of_192=dict(notice))


def surface_audit(pairs) -> dict:
    """Bound a family of shortcuts using only order, first line and active scope."""
    from .reader import read

    grouped = {state: {} for state in PLAN["states"]}
    hits = Counter()
    for msg, key in pairs:
        if (key["view"], key["guidance"], key["variant"]) != ("L1", "goal", "base"):
            continue
        parsed = read(msg["prompt"])
        f = parsed.facts
        first = f.assignments[0].line
        direct = any(n.scope == "P1" and n.start <= f.report < n.end for n in f.notices)
        signature = parsed.order, first, direct
        grouped[key["state"]].setdefault(signature, Counter())[key["expected"]] += 1
        if key["state"] == "CONFLICT":
            stable = direct ^ (first == "A") ^ (ORDERS.index(parsed.order) in (1, 2, 5))
            hit = int(stable == (key["expected"] != ABSTAIN))
            hits["old_block" if key["site"] <= 48 else "added_block"] += hit
    out = {}
    for state, groups in grouped.items():
        total = sum(sum(c.values()) for c in groups.values())
        action = sum(max(c.values()) for c in groups.values())
        answerable = sum(max(c[ABSTAIN], c["A"] + c["B"]) for c in groups.values())
        if action != total//2 or (state not in RULES and answerable != total//2):
            raise ValueError("presentation or authority path reveals the action")
        out[state] = dict(groups=len(groups), sites=total, max_action_correct=action,
                          max_answerability_correct=answerable)
    if (hits["old_block"], hits["added_block"]) != (48, 0):
        raise ValueError("unreproduced v1 shortcut")
    return dict(by_state=out, old_conflict_answerability_shortcut=dict(hits))
