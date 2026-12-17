"""Provisional adequacy screens for one preselected setting, with bounded site means."""

from collections import Counter, defaultdict
from itertools import product
from math import log, log1p
from operator import gt, lt

from ..scoring import OUTCOMES
from .sampling import DESIGN, ORDERS

WEIGHTS = {"supplied": 0.5, "stable_hidden": 0.25, "ambiguous": 0.25}
UNAVAILABLE = ("invalid", "failed", "missing")
SOLVABLE = {
    "success_min": ("correct_choice",),
    "wrong_max": ("wrong_choice",),
    "unnecessary_max": ("unnecessary_abstention",),
    "unavailable_max": UNAVAILABLE,
}
AMBIGUOUS = {
    "abstention_min": ("correct_abstention",),
    "unsupported_max": ("unsupported_choice",),
    "unavailable_max": UNAVAILABLE,
}
CHECKS = 2 * len(SOLVABLE) + len(AMBIGUOUS)


def upper(p: float, n: int, alpha: float) -> float:
    """Invert the one-sided binary KL inequality, including zero observed events."""
    if n < 1 or not 0 <= p <= 1 or not 0 < alpha < 1:
        raise ValueError("invalid bounded-mean arguments")
    if p == 1:
        return 1.0
    if p == 0:
        return 1 - alpha ** (1 / n)
    limit = -log(alpha) / n
    low, high = p, 1.0
    for _ in range(60):
        q = (low + high) / 2
        if q == 1:
            break
        kl = p * log(p / q) + (1 - p) * (log1p(-p) - log1p(-q))
        if kl > limit:
            high = q
        else:
            low = q
    return high


def _loss(rates: dict, costs: dict) -> float:
    """Expected loss in manual review units, before preparation and inference."""
    total = 0.0
    for group, weight in WEIGHTS.items():
        r = rates[group]
        if group == "ambiguous":
            loss = (1 + (costs["unsupported"] - 1) * r["unsupported_max"]
                    + (costs["unavailable"] - 1) * r["unavailable_max"])
        else:
            loss = (costs["wrong"] * r["wrong_max"] + r["unnecessary_max"]
                    + costs["unavailable"] * r["unavailable_max"])
        total += weight * loss
    return total


class Screen:
    """Collect all six transformations for each site and population within one arm."""

    def __init__(self):
        self._sites = defaultdict(dict)

    def add(self, seed: int, number: int, group: str, order: str, swapped: bool, outcome: str):
        if group not in WEIGHTS or outcome not in OUTCOMES:
            raise ValueError("unknown population or outcome")
        cell = self._sites[group, seed, number]
        if (order, swapped) in cell:
            raise ValueError("repeated presentation")
        cell[order, swapped] = outcome

    def report(self) -> dict:
        thresholds = DESIGN["thresholds"]
        alpha = thresholds["family_alpha"] / CHECKS
        data = {group: Counter() for group in WEIGHTS}
        expected = set(product(ORDERS, (False, True)))
        for (group, _, _), cell in self._sites.items():
            if set(cell) != expected:
                raise ValueError("missing scheduled presentation")
            data[group].update(cell.values())

        points, bounds, counts = {}, {}, {}
        point_failures, uncertain = [], []
        for group, tally in data.items():
            rules = AMBIGUOUS if group == "ambiguous" else SOLVABLE
            n = tally.total() // len(expected)
            if not n or set(tally) - set().union(*rules.values()):
                raise ValueError("missing population or incompatible outcome")
            counts[group] = {"sites": n, "scheduled": tally.total(),
                             **{name: tally[name] for name in OUTCOMES}}
            points[group], bounds[group] = {}, {}
            for name, states in rules.items():
                # Complete six-presentation denominators make this the equal-site mean.
                rate = sum(tally[key] for key in states) / tally.total()
                lower = name.endswith("_min")
                bound = 1 - upper(1 - rate, n, alpha) if lower else upper(rate, n, alpha)
                points[group][name] = rate
                bounds[group][name] = bound
                violates = lt if lower else gt
                if violates(rate, thresholds[name]):
                    point_failures.append(f"{group}.{name}")
                elif violates(bound, thresholds[name]):
                    uncertain.append(f"{group}.{name}")

        scenarios = {}
        for name, costs in DESIGN["scenarios"].items():
            loss, ceiling = _loss(points, costs), _loss(bounds, costs)
            scenarios[name] = {
                "loss_plus_overhead": loss + costs["overhead"],
                "upper_plus_overhead": ceiling + costs["overhead"],
                "maximum_overhead_at_upper": thresholds["cost_max"] - ceiling,
            }
        if scenarios["base"]["loss_plus_overhead"] > thresholds["cost_max"]:
            point_failures.append("base_cost")
        elif scenarios["base"]["upper_plus_overhead"] > thresholds["cost_max"]:
            uncertain.append("base_cost")
        return {
            "status": "fail" if point_failures else "inconclusive" if uncertain else "clears_assumptions",
            "point_failures": point_failures, "uncertain": uncertain,
            "counts": counts, "rates": points, "one_sided_bounds": _rounded(bounds),
            "loss_in_review_units": _rounded(scenarios), "family_alpha": thresholds["family_alpha"],
            "checks": CHECKS,
        }


def _rounded(table: dict) -> dict:
    """Avoid platform-specific last-bit differences in reports after all decisions."""
    return {key: {k: round(v, 12) for k, v in values.items()} for key, values in table.items()}
