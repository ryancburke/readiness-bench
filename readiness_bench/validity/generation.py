"""Blocked reference and diagnostic sampling, separate from the Phase 1 generator."""

import hashlib
import json
from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import Answer, jsonl, write_new
from ..prompts import CONDITIONS, render
from ..reference import (
    ALL, LINES, POLICIES, Result, Run, Site, Tie, expected_action, python_reference,
    stratum, verified_reference,
)

DESIGN = json.loads(Path(__file__).with_name("phase2a-v1.json").read_text(encoding="utf-8"))
DISTRIBUTIONS = ("reference", "challenge")
STRATA = ("stable", "reversal")


@dataclass(frozen=True)
class Case:
    site: Site
    focus: str
    tested_rule: str | None
    attempts: int


def _draw(rng: Random) -> tuple[Run, ...]:
    low, high = DESIGN["kg_range"]
    weights = rng.sample(range(low, high + 1), 10)
    lower, upper = DESIGN["kwh_range"]
    rate_low, rate_high = DESIGN["intensity_hundredths"]
    rows = []
    for (line, kind), kg in zip(product(LINES, "NNNCC"), weights, strict=True):
        first = max(lower, (kg * rate_low + 99) // 100)
        last = min(upper, kg * rate_high // 100)
        rows.append(Run(line, kind, kg, rng.randint(first, last)))
    return tuple(rows)


def _qualifies(rows: tuple[Run, ...], result: Result, rule: str, focus: str) -> bool:
    """Strict disagreements. Never count an arithmetic shortcut tie as a trap."""
    if focus == "unfiltered":
        return True
    if focus == "close":
        gap = abs(Fraction(result.a_kwh, result.a_kg) - Fraction(result.b_kwh, result.b_kg))
        return 0 < gap <= Fraction(DESIGN["close_gap_hundredths"], 100)
    if focus == "energy":
        delta = result.a_kwh - result.b_kwh
    elif focus == "production":
        delta = result.b_kg - result.a_kg  # lower kg looks more intensive
    else:
        eligible = [r for r in rows if rule == ALL or r.kind == "N"]
        ratios = {label: [Fraction(r.kwh, r.kg) for r in eligible if r.line == label]
                  for label in LINES}
        if focus == "mean":
            delta = (sum(ratios["A"]) / len(ratios["A"]) -
                     sum(ratios["B"]) / len(ratios["B"]))
        elif focus == "peak":
            values = ratios["A"] + ratios["B"]
            if values.count(max(values)) != 1:
                return False
            delta = max(ratios["A"]) - max(ratios["B"])
        else:
            raise ValueError(f"unknown challenge focus {focus}")
    return delta < 0 if result.winner == "A" else delta > 0


def sample(distribution: str, seed: int) -> list[Case]:
    if distribution not in DISTRIBUTIONS:
        raise ValueError("unknown distribution")
    namespace = f"{DESIGN['version']}:{distribution}:{seed}"
    rng, order = Random(namespace + ":draw"), Random(namespace + ":order")
    slots = list(product(STRATA, POLICIES, LINES, DESIGN["focuses"], POLICIES))
    order.shuffle(slots)
    cases = []
    for group, assigned, winner, focus, tested in slots:
        for attempt in range(1, DESIGN["max_attempts"] + 1):
            rows = _draw(rng)
            try:
                results = python_reference(Site(rows, assigned))
            except Tie:
                continue
            if stratum(results) != group:
                continue
            # The rule tested by a constraint is crossed with the assigned rule.
            if distribution == "challenge" and not _qualifies(rows, results[tested], tested, focus):
                continue
            if results[ALL].winner != winner:
                rows = tuple(r._replace(line="B" if r.line == "A" else "A") for r in rows)
            shuffled = Site(tuple(order.sample(rows, len(rows))), assigned)
            if distribution == "reference":
                cases.append(Case(shuffled, "reference", None, attempt))
            else:
                cases.append(Case(shuffled, focus, tested, attempt))
            break
        else:
            raise RuntimeError(f"sampling limit reached for {namespace}, {group}, {focus}, {tested}")
    return cases


def write_inputs(directory: Path, distribution: str, seed: int) -> None:
    """Use the unmodified renderer and both reference implementations on accepted sites."""
    cases = sample(distribution, seed)
    namespace = f"{DESIGN['version']}:{distribution}:{seed}"
    prompts, keys, sites = [], [], []
    for number, case in enumerate(cases, 1):
        site = case.site
        truth = verified_reference(site)
        sites.append({
            "site": number, "policy": site.policy, "stratum": stratum(truth),
            "focus": case.focus, "tested_rule": case.tested_rule, "attempts": case.attempts,
            "runs": [row._asdict() for row in site.runs],
            "reference": {rule: result._asdict() for rule, result in truth.items()},
        })
        for layout, supplied, guided in CONDITIONS:
            visible = site.policy if supplied else None
            prompt = render(site.runs, layout, visible, guided)
            rid = hashlib.sha256(f"{namespace}\n{prompt}".encode()).hexdigest()[:32]
            prompts.append({"id": rid, "prompt": prompt})
            keys.append(asdict(Answer(rid, number, stratum(truth), layout, supplied, guided,
                                      expected_action(truth, visible))))
    if len({k["id"] for k in keys}) != len(keys):
        raise ValueError("duplicate request ID")
    Random(namespace + ":schedule").shuffle(prompts)
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "private").mkdir(mode=0o700)
    write_new(directory / "prompts.jsonl", jsonl(prompts))
    write_new(directory / "private/answers.jsonl", jsonl(keys))
    write_new(directory / "private/sites.jsonl", jsonl(sites))
