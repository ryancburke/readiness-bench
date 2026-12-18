"""Fresh manufacturing sites. No Phase 3B sites, prompts or replies are used."""

from dataclasses import dataclass, replace
from fractions import Fraction
from random import Random

from ..comparison.sites import Facts, ORDERS, candidate, intensities, join, orient, verify
from ..reference import ALL, EXCLUDE

VERSION = "phase3c-v1"
SEED = 33001
MODELS = ("4b", "14b")
TASKS = ("coded", "named", "join", "dated", "sum", "grouped", "totals", "rate",
         "policy", "missing", "R0", "R2")
EXTRA = (1, 2, 7, 12, 13, 14, 19, 24)
VARIANTS = ("base", "entity", "options", "evidence")
BUDGET = len(TASKS) * (24 + 3 * len(EXTRA))
# Compare within sites. Withholding policy changes the correct action on reversals.
CONTRASTS = (("coded", "named"), ("dated", "join"), ("grouped", "totals"),
             ("totals", "rate"), ("policy", "rate"), ("R0", "R2"), ("R2", "grouped"))


@dataclass(frozen=True)
class Site:
    slot: int
    stratum: str
    order: str
    facts: Facts
    query: str
    second_query: bool
    target_first: bool
    targets: tuple[str, str]
    all_first: bool


def draw(slot: int, stable: bool, rule: str, aligned: bool, peak_aligned: bool) -> Facts:
    """Control the success of the larger-energy and peak-reading shortcuts."""
    rng = Random(f"{SEED}/factory/{slot}")
    for _ in range(20000):
        data = candidate(rng)
        runs = join(data)
        worlds = {r: intensities(runs, r) for r in (ALL, EXCLUDE)}
        gap = min(abs(x["A"] - x["B"]) / max(x.values()) for x in worlds.values())
        if not Fraction(1, 10) <= gap < Fraction(3, 5):
            continue
        winners = {k: max(x, key=x.get) for k, x in worlds.items()}
        if (winners[ALL] == winners[EXCLUDE]) != stable:
            continue
        energy = {l: [r.kwh for r in runs if r.line == l and (rule == ALL or r.kind == "N")]
                  for l in "AB"}
        larger = {l: sum(x) for l, x in energy.items()}
        peak = {l: max(x) for l, x in energy.items()}
        if larger["A"] == larger["B"] or peak["A"] == peak["B"]:
            continue
        heavy = max(larger, key=larger.get)
        if ((heavy == winners[rule]) == aligned and
                (max(peak, key=peak.get) == heavy) == peak_aligned):
            return replace(data, rule=rule)
    raise RuntimeError(f"sampling exhausted at slot {slot}")


def sites() -> list[Site]:
    rng = Random(SEED)
    slots = list(range(1, 25))
    stable = {i for i in slots if ((i - 1) // 2) % 2 == ((i - 1) // 4) % 2}
    # Balance each binary feature within stratum and within the matched subset.
    def half():
        result = set()
        for same in (True, False):
            for extra in (True, False):
                group = [i for i in slots if (i in stable) == same and (i in EXTRA) == extra]
                result.update(rng.sample(group, len(group) // 2))
        return result

    include, peak, after, second, target_first, distractor, all_first = (half() for _ in range(7))
    records = []
    for i in slots:
        q, j = divmod(i - 1, 4)
        winner, first = ("AA", "BB", "AB", "BA")[j]
        # Within each order, invert both winners with one first line. This
        # keeps the 2 x 2 grid for sums and breaks the energy shortcut.
        aligned = (first == "A") == (q in (0, 1, 5))
        raw = draw(i, i in stable, ALL if i in include else EXCLUDE, aligned, i in peak)
        data = orient(raw, verify(raw) != winner, first)
        if verify(data) != winner:
            raise ValueError("orientation error")
        cut = int(data.assignments[0][4])
        # Each line has exactly one normal run either side of the change.
        [query] = [rid for (rid, day, status, _), run in zip(data.runs, join(data), strict=True)
                   if status == "normal" and run.line == winner and (int(day) >= cut) == (i in after)]
        if i in after:
            # Six probes hit the inclusive start and exclusive end exactly.
            day = cut if sorted(after).index(i) % 2 == 0 else cut + 1 + rng.randrange(31 - cut)
            runs = tuple((key, str(day), status, kg) if key == query else (key, d, status, kg)
                         for key, d, status, kg in data.runs)
            data = replace(data, runs=runs)
            if verify(data) != winner:
                raise ValueError("date edit changed the eligible totals")
        lo = rng.randint(100, 800)
        pair = tuple(f"{v / 1000:.3f}" for v in (lo, lo + rng.randint(120, 400)))
        if (winner == "A") == (i in distractor):
            pair = pair[::-1]
        records.append(Site(i, "stable" if i in stable else "reversal", ORDERS[q],
                            data, query, i in second, i in target_first, pair, i in all_first))
    return records
