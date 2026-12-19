"""Post hoc development checks. These are deterministic procedures, never model scores."""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product

from ..phase4a.diagnostics import proxies
from ..phase4a.domain import ABSTAIN, ALL, FLIP, LINES, NORMAL, RULES, Evidence
from ..phase4a.reader import read
from ..scoring import CORRECT, classify
from .generate import ORDERS, PLAN, Site, project


def require(test, message):
    if not test:
        raise ValueError(message)


def strategies(f: Evidence, reverse: bool, lower=False) -> dict[str, str]:
    """The old shortcuts see only decoded public evidence, never the source or expected answer."""
    active = [n for n in f.notices if n.start <= f.report < n.end]
    plant = {n.rule for n in active if n.scope == "P1"}
    parent = {n.rule for n in active if n.scope == f.parent}
    counts = Counter(n.scope for n in active)
    singleton = plant or {n.rule for n in active if counts[n.scope] == 1}
    selected = plant or parent
    first = f.assignments[0]
    totals = defaultdict(lambda: [0, 0])
    for r in f.runs:
        [line] = [a.line for a in f.assignments if a.meter == r.meter and a.start <= r.day < a.end]
        same = (r.meter == first.meter) == (first.start <= r.day < first.end)
        for shortcut, destination in ((False, line), (True, first.line if same else FLIP[first.line])):
            for rule in RULES:
                if rule == ALL or r.status == "production":
                    pair = totals[shortcut, rule, destination]
                    pair[0] += r.kwh
                    pair[1] += r.kg

    def decide(rules, *, one_row=False, positional=False, biased=False, round_early=False):
        choices = set()
        for rule in rules or RULES:
            if reverse and positional:
                rule = NORMAL if rule == ALL else ALL
            a, x = totals[one_row, rule, "A"]
            b, y = totals[one_row, rule, "B"]
            if not x or not y:
                return "UNDEFINED"
            left, right = Fraction(a, x), Fraction(b, y)
            if biased:
                left *= Fraction(21, 20)
            if round_early:
                left, right = round(left, 1), round(right, 1)
            if left == right:
                return "TIE"
            choices.add("A" if (left > right) != lower else "B")
        return choices.pop() if len(choices) == 1 else ABSTAIN

    return dict(correct=decide(selected), no_notices=decide(set()), plant_only=decide(plant),
                equal_priority=decide(plant | parent), parent_first=decide(parent or plant),
                singleton=decide(singleton), first_assignment=decide(selected, one_row=True),
                first_rule=decide(selected, positional=True),
                combined=decide(singleton, one_row=True, positional=True),
                A_rate_high_5pct=decide(selected, biased=True), early_rounding=decide(selected, round_early=True))


def procedures(rows):
    counts, decisions = defaultdict(Counter), 0
    for f, reverse, target in rows:
        guesses = strategies(f, reverse)
        require(guesses["correct"] == target, "diagnostic reference mismatch")
        decisions += 1
        for name, result in guesses.items():
            counts[name][classify(target, {"response": result})] += 1
    for tally in counts.values():
        tally["matches"] = sum(tally[key] for key in CORRECT)
    return dict(cases=decisions, outcomes=dict(counts))


def prior(panel):
    """Check that the v2 failure actually reproduces before comparing against the successor."""
    rows = []
    for msg, key in panel:
        if (key["view"], key["guidance"], key["variant"]) == ("L5", "goal", "base"):
            rows.append((read(msg["prompt"]).facts, False, key["expected"]))
    results = procedures(rows)
    require(results["cases"] == 384, "unexpected reference panel")
    for field, hits in dict(no_notices=288, plant_only=336, parent_first=336,
                            equal_priority=360, combined=384, A_rate_high_5pct=384).items():
        require(results["outcomes"][field]["matches"] == hits, "unexpected v2 procedure result")
    return results


def design(sites: list[Site]) -> dict:
    by_order, by_catalogue, by_rule, shifts = Counter(), Counter(), defaultdict(Counter), Counter()
    gaps = defaultdict(list)
    for site in sites:
        data, base = site.base, site.physical()
        require(sum(a != b for a, b in zip(site.lines, site.delayed, strict=True)) == 1,
                "time change must move exactly one physical event")
        require(data.assignments[0] == site.later[0], "first assignment changed")
        pair = tuple(w.choice for w in base)
        by_order[site.style.order, data.assignments[0].line, pair, site.near] += 1
        by_catalogue[data.parent, site.style.names[0], site.reverse_rules, pair] += 1
        for w, moved in zip(base, site.physical(True), strict=True):
            left, right = w.a_kwh*w.b_kg, w.b_kwh*w.a_kg
            gap = 100*Fraction(abs(left-right), max(left, right))
            near = w.rule == site.near
            ok = 0 < gap <= PLAN["near_max_pct"] if near else PLAN["wide_min_pct"] <= gap <= PLAN["wide_max_pct"]
            require(ok, "gap outside declared stratum")
            gaps["near" if near else "wide"].append(float(gap))
            shifts[w.rule] += moved.choice != w.choice
            for name, prediction in proxies(data, w).items():
                by_rule[w.rule][name] += prediction == w.choice
        for state in PLAN["states"]:
            f = project(site, state)
            require(Counter(n.rule for n in f.notices) == {ALL: 3, NORMAL: 3}, "unequal rule counts")
            if state.startswith("group_") and state != "group_conflict":
                counts = Counter(n.scope for n in f.notices if n.start <= f.report < n.end)
                require(1 <= counts["G1"] == counts["G2"] <= 2 and not counts["P1"], "singleton cue")
    pairs = list(product(LINES, repeat=2))
    require(by_order == dict.fromkeys(product(ORDERS, LINES, pairs, RULES), 1), "order or gap imbalance")
    require(by_catalogue == dict.fromkeys(product(("G1", "G2"), ("RED", "BLUE"), (False, True), pairs), 3),
            "catalogue association")
    require(shifts[ALL] == 48 and 0 < shifts[NORMAL] < 96, "no transfer discrimination")
    for counts in by_rule.values():
        require(counts["mean_of_ratios"] == 48 and all(32 <= n <= 64 for n in counts.values()),
                "arithmetic proxy outside development bounds")
    return dict(physical_sites=len(sites), order_cells=len(by_order), catalogue_cells=len(by_catalogue),
                transfer_winner_changes=dict(shifts), arithmetic_matches_per_96=dict(by_rule),
                relative_gap_pct={k: dict(n=len(v), min=round(min(v), 6), max=round(max(v), 6))
                                  for k, v in gaps.items()})


def validate_links(rows: dict, *, report=20, delay=1):
    """Claim a contrast only when the two public texts differ in the specified locations.
    Rows are keyed by (state, variant) for a single site, view, task and guidance.
    """
    def compare(kind, left, right, variant="base"):
        a, ka = rows[left, "base"]
        b, kb = rows[right, variant]
        if kind in ("parent", "same_conflict", "cause", "expiry", "local_conflict", "transfer"):
            changes = [(x, y) for x, y in zip(a.split(), b.split(), strict=True) if x != y]
            if kind == "transfer":
                require(len(changes) == 2 and changes[0] == changes[1]
                        and delay > 0 and all(int(x)+delay == int(y) for x, y in changes),
                        "date contrast changed other tokens")
            elif kind in ("expiry", "local_conflict"):
                require(changes == [(str(report), str(report+1))], "more than one notice activation")
            else:
                require(len(changes) == 1 and set(changes[0]) == {"G1", "G2"}, "non-isolated parent")
        elif kind == "reinterpret":
            changes = [(x, y) for x, y in zip(a.splitlines(), b.splitlines(), strict=True) if x != y]
            require(1 <= len(changes) <= 2 and all("production" in x and "production" in y
                        for x, y in changes), "changed something besides the definitions")
        elif kind == "position":
            require(a != b and Counter(a.splitlines()) == Counter(b.splitlines()),
                    "position control must preserve every line")
        return dict(kind=kind, first=ka["id"], second=kb["id"], changes=ka["expected"] != kb["expected"])

    yield compare("parent", "group_all", "group_normal")
    yield compare("cause", "missing", "group_conflict")
    yield compare("same_conflict", "plant_conflict_g1", "plant_conflict_g2")
    for rule in ("all", "normal"):
        opposite = "normal" if rule == "all" else "all"
        yield compare("expiry", "group_"+opposite, "plant_"+rule)
        parent = rows["plant_"+rule, "base"][1]["parent"].lower()
        yield compare("local_conflict", "plant_"+rule, "plant_conflict_"+parent)
        for variant in ("transfer", "reinterpret"):
            if ("group_"+rule, variant) in rows:
                yield compare(variant, "group_"+rule, "group_"+rule, variant)
    for (state, variant), (_, key) in rows.items():
        if variant in PLAN["controls"]:
            base = rows[state, "base"][1]
            target = FLIP[base["expected"]] if variant in ("entity", "lower") else base["expected"]
            require(key["expected"] == target, "invalid presentation control")
            if variant != "entity":
                require(base["inventory"] == key["inventory"], "semantic drift in presentation control")
            yield compare(variant, state, state, variant)
