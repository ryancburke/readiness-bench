"""A complete balance of policy winners, first line and answer order."""

from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from random import Random

from ..comparison.sites import Facts, ORDERS, candidate, intensities, join, orient, totals
from ..reference import ALL, EXCLUDE

SEED, VERSION = 34001, "phase3d-v1"
MODELS = ("4b", "14b")
SCHEMAS = ("coded", "named")
COMPUTATION = ("raw", "resolved", "rates")
RULES = ("ALL", "NORMAL", "UNKNOWN")
VARIANTS = ("base", "entity", "options", "evidence")
CELLS = tuple(product(SCHEMAS, COMPUTATION, RULES))
SITES = range(1, 49)
# One of each (all winner, normal winner, first displayed line) combination.
EXTRA = (1, 10, 19, 28, 37, 46, 7, 16)
BUDGET = len(CELLS) * (len(SITES) + 3 * len(EXTRA))
TIME_LIMIT_S = 3600


@dataclass(frozen=True)
class Site:
    slot: int
    order: str
    stratum: str
    facts: Facts
    all_first: bool
    codes: tuple[str, ...]


def draw(slot: int, stable: bool, aligned: tuple[bool, bool]) -> Facts:
    """No private policy assignment. Each physical site will be used under both rules."""
    rng = Random(f"{SEED}/factory/{slot}")
    for _ in range(50000):
        data = candidate(rng)
        runs = join(data)
        winners = []
        for policy, agree in zip((ALL, EXCLUDE), aligned, strict=True):
            x = intensities(runs, policy)
            gap = abs(x["A"] - x["B"]) / max(x.values())
            if not Fraction(1, 10) <= gap < Fraction(3, 5):
                break
            energy = {l: v[1] for l, v in totals(runs, policy).items()}
            winner = max(x, key=x.get)
            if energy["A"] == energy["B"] or (max(energy, key=energy.get) == winner) != agree:
                break
            winners.append(winner)
        if len(winners) == 2 and (winners[0] == winners[1]) == stable:
            return data
    raise RuntimeError(f"sampling exhausted for {slot}")


def sites() -> list[Site]:
    rng = Random(SEED)
    flags = {s: list(product((False, True), repeat=3)) * 3 for s in (False, True)}
    for group in flags.values():
        rng.shuffle(group)
    result = []
    for slot, (order, a, n, first) in enumerate(product(ORDERS, "AB", "AB", "AB"), 1):
        stable = a == n
        align_all, align_normal, all_first = flags[stable].pop()
        raw = draw(slot, stable, (align_all, align_normal))
        x = intensities(join(raw), ALL)
        data = orient(raw, max(x, key=x.get) != a, first)
        codes = tuple(rng.sample("bcdfghjkmnpqrtuvwxyz", 10))
        result.append(Site(slot, order, "stable" if stable else "reversal", data, all_first, codes))
    return result
