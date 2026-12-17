"""Descriptive comparisons, with a single contribution per site in each cell."""

from collections import Counter, defaultdict
from statistics import mean, median

from ..reference import ABSTAIN, POLICIES
from ..scoring import CORRECT, OUTCOMES, classify
from .sampling import ARMS, DESIGN, FLIP, Case, bins, gap
from .schedule import Observation


def _control(focus: str) -> str:
    if focus in ("mean", "peak", "lowest-production", "energy"):
        return focus + "/abstain"
    return focus


def canonical(rows: list[Observation]) -> list[Observation]:
    return [t for t in rows if t.key.order == "original" and not t.key.swapped]


def accuracy(rows: list[Observation]) -> list[dict]:
    counts = defaultdict(Counter)
    for t in canonical(rows):
        k = t.key
        status = {name: classify(k.expected, {"response": choice}) for name, choice in t.actions.items()}
        for seed in ("pooled", str(k.seed)):
            for group in ("all", t.case.group):
                for name, outcome in status.items():
                    counts[k.arm, seed, group, k.supplied, name][outcome] += 1
    result = []
    for (arm, seed, group, supplied, name), c in sorted(counts.items()):
        correct = sum(c[s] for s in CORRECT)
        result.append({
            "arm": arm, "seed": seed, "stratum": group,
            "policy": "supplied" if supplied else "withheld", "method": name,
            "sites": c.total(), "correct": correct, "success_pct": round(100 * correct / c.total(), 6),
            **{s: c[s] for s in OUTCOMES},
        })
    return result


def presentations(rows: list[Observation]) -> list[dict]:
    # Compare physical actions, including abstentions. Separate label-only changes
    # at a fixed order from order-only changes at a fixed label assignment.
    lookup = {(t.key.arm, t.key.seed, t.key.number, t.key.supplied, t.key.order, t.key.swapped): t
              for t in rows}
    counts = defaultdict(Counter)
    for t in rows:
        k = t.key
        site = (k.arm, k.seed, k.number, k.supplied)
        base = lookup[*site, "original", False]
        order_control = lookup[*site, "original", k.swapped]
        label_control = lookup[*site, k.order, False]
        for name, choice in t.actions.items():
            physical = FLIP[choice] if k.swapped else choice
            prior = base.actions[name]
            c = counts[k.arm, k.population, k.order, k.swapped, name]
            c["sites"] += 1
            c["correct"] += choice == k.expected
            c["base_correct"] += prior == base.key.expected
            c["physical_changes"] += physical != prior
            c["order_only_changes"] += choice != order_control.actions[name]
            c["label_only_changes"] += physical != label_control.actions[name]
    return [
        {"arm": arm, "population": pop, "order": order, "swapped": swapped,
         "method": method, **c, "gain_pp": round(100 * (c["correct"] - c["base_correct"]) / c["sites"], 6)}
        for (arm, pop, order, swapped, method), c in sorted(counts.items())
    ]


def _band(case: Case) -> str:
    assigned = bins(case.truth)[POLICIES.index(case.site.policy)]
    return "close" if assigned <= 2 else "medium" if assigned <= 6 else "wide"


def compare(rows: list[Observation]) -> tuple[list[dict], dict]:
    source = [t for t in canonical(rows) if t.key.supplied]
    controls = {t.case.pair: t for t in source if t.key.arm == "matched"}
    counts = defaultdict(Counter)
    blocks = defaultdict(Counter)
    for t in source:
        case = t.case
        if case.arm != "challenge":
            continue
        control = controls.pop(case.pair)
        if _band(case) != _band(control.case) or t.key.expected != control.key.expected:
            raise ValueError("inconsistent decision pair")
        bucket = blocks[case.seed, case.group, case.site.policy, t.key.expected]
        for focus in DESIGN["focuses"]:
            decision = t.actions[_control(focus)]
            wrong = decision == FLIP[t.key.expected]
            bucket[focus] += wrong
            if case.tested == case.site.policy and case.focus == focus and not wrong:
                raise ValueError("visible shortcut did not fail as constructed")
        for name, choice in t.actions.items():
            a = control.actions[name] == control.key.expected
            b = choice == t.key.expected
            targeted = "on-target" if case.tested == case.site.policy else "other-rule"
            for subset in ("pooled", str(case.seed), case.group, _band(case),
                           f"{case.focus}/{targeted}"):
                c = counts[subset, name]
                c["pairs"] += 1
                c["matched_correct"] += a
                c["challenge_correct"] += b
                c["matched_only"] += a and not b
                c["challenge_only"] += b and not a
                c["matched_abstain"] += control.actions[name] == ABSTAIN
                c["challenge_abstain"] += choice == ABSTAIN
    coverage = {f: min(c[f] for c in blocks.values()) for f in DESIGN["focuses"]}
    if controls or min(coverage.values()) < 1:
        raise ValueError("incomplete strict counterexample coverage")

    def change(c):
        return 100 * (c["matched_only"] - c["challenge_only"]) / c["pairs"]

    comparisons = [{"subset": subset, "method": name, **c, "reduction_pp": round(change(c), 6)}
                   for (subset, name), c in sorted(counts.items())]
    gates = {}
    for focus in DESIGN["primary_checks"]:
        method = _control(focus)
        pooled = change(counts["pooled", method])
        positive = sum(change(counts[str(s), method]) > 0 for s in DESIGN["seeds"])
        gates[focus] = {
            "reduction_pp": round(pooled, 6), "positive_seeds": positive,
            "passes": pooled >= DESIGN["minimum_difference_pp"] and positive >= DESIGN["minimum_positive_seeds"],
        }
    return comparisons, {"minimum_strict_errors_per_block": coverage, "discrimination": gates}


def tie_sensitivity(comparisons: list[dict]) -> list[dict]:
    """Secondary diagnostics only. A tie still counts as a refusal in the main score."""
    rows = []
    for r in comparisons:
        if r["subset"] != "pooled" or r["method"] not in map(_control, DESIGN["focuses"]):
            continue
        n = r["pairs"]
        for arm in ("matched", "challenge"):
            hits, ties = r[f"{arm}_correct"], r[f"{arm}_abstain"]
            rows.append({
                "arm": arm, "method": r["method"], "sites": n, "correct": hits,
                "wrong": n - hits - ties, "ties": ties,
                "non_tied_accuracy_pct": round(100 * hits / (n - ties), 6) if ties < n else None,
                "half_credit_pct": round(100 * (hits + ties / 2) / n, 6),
                "inverted_pct": round(100 * (n - hits - ties) / n, 6),
            })
    return rows


def margins(cases: list[Case]) -> tuple[list[dict], dict]:
    paired = {c.pair: c for c in cases if c.arm == "matched"}
    pairs, summary = [], {}
    for c in cases:
        if c.arm != "challenge":
            continue
        other = paired[c.pair]
        row = {"pair": c.pair, "stratum": c.group, "policy": c.site.policy,
               "focus": c.focus, "tested": c.tested, "assigned_band": _band(c)}
        for i, rule in enumerate(POLICIES):
            a, b = gap(other.truth[rule]), gap(c.truth[rule])
            row.update({f"{rule}_bin": bins(c.truth)[i], f"{rule}_matched": str(a),
                        f"{rule}_challenge": str(b), f"{rule}_absolute_difference": float(abs(a - b))})
        pairs.append(row)
    for rule in POLICIES:
        diffs = [r[f"{rule}_absolute_difference"] for r in pairs]
        summary[rule] = {"max_discrepancy": max(diffs), "mean_discrepancy": mean(diffs)}
    for arm in ARMS:
        group = [c for c in cases if c.arm == arm]
        summary[arm] = {"assigned_bands": Counter(_band(c) for c in group),
                        "median_assigned": median(float(gap(c.truth[c.site.policy])) for c in group)}
    return pairs, summary
