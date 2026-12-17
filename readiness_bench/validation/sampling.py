"""Fresh site clusters with exact joint gap-bin matching across both policies."""

import json
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

from ..reference import (
    ALL, EXCLUDE, LINES, POLICIES, Result, Results, Run, Site, Tie,
    python_reference, stratum, verified_reference,
)
from ..validity.generation import STRATA, _draw

DESIGN = json.loads(Path(__file__).with_name("phase2b-v1.json").read_text(encoding="utf-8"))
ARMS = ("unfiltered", "matched", "challenge")
ORDERS = ("original", "reverse", "shuffle")
FLIP = {"A": "B", "B": "A", "INSUFFICIENT": "INSUFFICIENT"}


def stream(*parts: object) -> Random:
    return Random(":".join(map(str, (DESIGN["version"], *parts))))


def swap(rows: tuple[Run, ...]) -> tuple[Run, ...]:
    return tuple(r._replace(line=FLIP[r.line]) for r in rows)


def gap(result: Result) -> Fraction:
    return abs(Fraction(result.a_kwh, result.a_kg) - Fraction(result.b_kwh, result.b_kg))


def bins(truth: Results) -> tuple[int, int]:
    def index(r: Result) -> int:
        numerator = abs(r.a_kwh * r.b_kg - r.b_kwh * r.a_kg)
        return -(-numerator * DESIGN["gap_bins_per_unit"] // (r.a_kg * r.b_kg))
    return index(truth[ALL]), index(truth[EXCLUDE])


@dataclass(frozen=True)
class Case:
    arm: str
    seed: int
    number: int
    site: Site
    truth: Results
    focus: str | None = None
    tested: str | None = None

    @property
    def group(self) -> str:
        return stratum(self.truth)

    @property
    def pair(self) -> str | None:
        return None if self.arm == "unfiltered" else f"{self.seed}-{self.number}"

    def orders(self) -> dict[str, tuple[Run, ...]]:
        original = self.site.runs
        rng = stream(self.arm, self.seed, self.number, "shuffle")
        for _ in range(100):
            shuffled = tuple(rng.sample(original, len(original)))
            if shuffled != original and shuffled != original[::-1]:
                return dict(zip(ORDERS, (original, original[::-1], shuffled), strict=True))
        raise RuntimeError("no distinct order")


def _misleads(site: Site, result: Result, rule: str, focus: str) -> bool:
    """Compare the losing and winning lines strictly, excluding shortcut ties."""
    def value(label: str) -> int | Fraction:
        raw = [r for r in site.runs if r.line == label]
        if focus == "energy-digits":
            return sum(len(str(r.kwh)) for r in raw)
        if focus == "production-digits":
            return -sum(len(str(r.kg)) for r in raw)
        if focus == "maximum-energy":
            return max(r.kwh for r in raw)
        if focus == "minimum-production":
            return -min(r.kg for r in raw)
        eligible = [r for r in raw if rule == ALL or r.kind == "N"]
        if focus == "energy":
            return sum(r.kwh for r in eligible)
        if focus == "lowest-production":
            return -sum(r.kg for r in eligible)
        ratios = [Fraction(r.kwh, r.kg) for r in eligible]
        if focus == "mean":
            return sum(ratios) / len(ratios)
        if focus == "peak":
            return max(ratios)
        raise ValueError(f"unknown focus {focus}")

    return value(FLIP[result.winner]) > value(result.winner)


def _draws(arm: str, seed: int):
    rng = stream(arm, seed, "draw")
    for number in range(1, DESIGN["draw_limit_per_stream"] + 1):
        site = Site(_draw(rng), ALL)
        try:
            truth = python_reference(site)
        except Tie:
            continue
        yield number, site, truth
    raise RuntimeError(f"draw limit reached in {arm} seed {seed}")


def _case(arm, seed, number, slot, site, truth) -> Case:
    group, assigned, winner, focus, tested = slot
    rows = site.runs if truth[ALL].winner == winner else swap(site.runs)
    shuffled = stream(arm, seed, number, "original").sample(rows, len(rows))
    final = Site(tuple(shuffled), assigned)
    verified = verified_reference(final)
    if stratum(verified) != group or verified[ALL].winner != winner:
        raise ValueError("unbalanced orientation")
    return Case(arm, seed, number, final, verified,
                focus if arm == "challenge" else None, tested if arm == "challenge" else None)


def generate(seed: int) -> tuple[list[Case], dict[str, int]]:
    """One independent stream per arm. Match by queued demand, never by control score."""
    slots = list(product(STRATA, POLICIES, LINES, DESIGN["focuses"], POLICIES))
    stream(seed, "slots").shuffle(slots)
    cases, attempts = [], {}
    needed = defaultdict(deque)
    for arm in ("unfiltered", "challenge"):
        proposals = _draws(arm, seed)
        for number, slot in enumerate(slots, 1):
            group, _, _, focus, tested = slot
            while True:
                attempts[arm], site, truth = next(proposals)
                if stratum(truth) != group:
                    continue
                if arm == "challenge":
                    cell = bins(truth)
                    if max(cell) > DESIGN["max_gap_bins"]:
                        continue
                    if group == "reversal" and sum(cell) > DESIGN["reversal_max_sum_bins"]:
                        continue
                    if not _misleads(site, truth[tested], tested, focus):
                        continue
                    needed[group, cell].append((number, slot))
                cases.append(_case(arm, seed, number, slot, site, truth))
                break

    for attempts["matched"], site, truth in _draws("matched", seed):
        cell = stratum(truth), bins(truth)
        if cell in needed:
            number, slot = needed[cell].popleft()
            cases.append(_case("matched", seed, number, slot, site, truth))
            if not needed[cell]:
                del needed[cell]
            if not needed:
                break
    return sorted(cases, key=lambda c: (c.arm, c.number)), attempts


def check_design(cases: list[Case], seeds: list[int]) -> None:
    signatures = {tuple(sorted((r.kind, r.kg, r.kwh) for r in c.site.runs)) for c in cases}
    if len(signatures) != len(cases):
        raise ValueError("repeated site measurements")
    blocks = Counter((c.arm, c.seed, c.group, c.site.policy, c.truth[ALL].winner) for c in cases)
    expected = product(ARMS, seeds, STRATA, POLICIES, LINES)
    if blocks != Counter({k: len(DESIGN["focuses"]) * 2 for k in expected}):
        raise ValueError("incomplete or unbalanced blocks")
    slots = Counter((c.seed, c.group, c.site.policy, c.truth[ALL].winner, c.focus, c.tested)
                    for c in cases if c.arm == "challenge")
    if slots != Counter(product(seeds, STRATA, POLICIES, LINES, DESIGN["focuses"], POLICIES)):
        raise ValueError("incomplete focus coverage")
    controls = {c.pair: c for c in cases if c.arm == "matched"}
    for c in cases:
        if c.arm != "challenge":
            continue
        other = controls.pop(c.pair, None)
        if (other is None or other.site.policy != c.site.policy or other.group != c.group
                or other.truth[ALL].winner != c.truth[ALL].winner or bins(other.truth) != bins(c.truth)):
            raise ValueError("mismatched pair")
        if any(abs(gap(c.truth[p]) - gap(other.truth[p])) >= Fraction(1, DESIGN["gap_bins_per_unit"])
               for p in POLICIES):
            raise ValueError("gap tolerance exceeded")
