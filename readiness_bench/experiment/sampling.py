"""Prespecified development draws and diagnostic cues, independent of responses."""

import json
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random
from statistics import mean

from ..reference import ALL, EXCLUDE, LINES, POLICIES, Run, Site, Tie, python_reference, stratum, verified_reference

DESIGN = json.loads(Path(__file__).with_name("phase2c-v1.json").read_bytes())


@dataclass(frozen=True)
class Case:
    number: int
    site: Site
    digits: int
    band: int
    target: str
    attempts: int
    output: str  # first or second opaque field
    normal: str  # which status code denotes a normal run


def eligible(site: Site) -> tuple[Run, ...]:
    return tuple(r for r in site.runs if site.policy == ALL or r.kind == "N")


def relative_gap(site: Site) -> Fraction:
    total = python_reference(site)[site.policy]
    a = total.a_kwh * total.b_kg
    b = total.b_kwh * total.a_kg
    return Fraction(abs(a - b), max(a, b))


def compare(a, b) -> str:
    return "A" if a > b else "B" if a < b else "tie"


def shortcut(site: Site, target: str) -> str:
    def value(line: str):
        group = [r for r in eligible(site) if r.line == line]
        if target == "mean":
            return mean(Fraction(r.kwh, r.kg) for r in group)
        if target == "energy":
            return sum(r.kwh for r in group)
        if target == "production":
            return -sum(r.kg for r in group)
        raise ValueError("unknown shortcut")
    return compare(value("A"), value("B"))


def invert_status(site: Site) -> Site:
    return Site(tuple(r._replace(kind="N" if r.kind == "C" else "C") for r in site.runs), site.policy)


def generate() -> list[Case]:
    seed = DESIGN["seed"]
    maps = list(product(("X17", "X42"), ("P", "Q"))) * 6
    Random(f"{seed}/maps").shuffle(maps)
    cases = []
    for s, p, winner, d in product(range(2), range(2), LINES, range(3)):
        digits = DESIGN["digits"][d]
        band = (d + s + p) % 3
        target = DESIGN["targets"][(d + 2*s + p) % 3]
        number = len(cases) + 1
        rng = Random(f"{seed}/site/{number}")
        for attempt in range(1, DESIGN["max_attempts"] + 1):
            values = iter(rng.sample(range(10 ** (digits-1), 10 ** digits), 16))
            rows = [Run(line, kind, next(values), next(values))
                    for line, kind in product(LINES, "NNCC")]
            rng.shuffle(rows)
            site = Site(tuple(rows), POLICIES[p])
            try:
                truth = python_reference(site)
                if stratum(truth) != ("stable", "reversal")[s] or truth[site.policy].winner != winner:
                    continue
                gap = relative_gap(site)
                if band != sum(gap * 100 >= cut for cut in DESIGN["gap_cutoffs_percent"]):
                    continue
                if shortcut(site, target) in (winner, "tie"):
                    continue
                python_reference(invert_status(site))
            except Tie:
                continue
            verified_reference(site)
            cases.append(Case(number, site, digits, band, target, attempt, *maps.pop()))
            break
        else:
            raise RuntimeError(f"sampling exhausted in slot {number}")
    if len({tuple(sorted((r.kg, r.kwh) for r in c.site.runs)) for c in cases}) != 24:
        raise ValueError("duplicate sites")
    return cases


def cue_audit(sites: list[Site]) -> dict:
    """Compare direct column fingerprints and both interpretations of a status key."""
    counts = Counter()
    for site in sites:
        kg, kwh = ([getattr(r, field) for r in site.runs] for field in ("kg", "kwh"))
        counts["sites"] += 1
        for name, measure in (("sum", sum), ("max", max), ("min", min),
                              ("range", lambda x: max(x) - min(x)),
                              ("unique", lambda x: len(set(x)))):
            # Compare both directions. Ties are retained, never silently resolved.
            label = compare(measure(kg), measure(kwh))
            counts[name + "/" + {"A": "kg", "B": "kwh", "tie": "tie"}[label]] += 1
        counts["normal_more_frequent"] += sum(r.kind == "N" for r in site.runs) * 2 > len(site.runs)
        if site.policy == EXCLUDE:
            try:
                same = (python_reference(site)[EXCLUDE].winner ==
                        python_reference(invert_status(site))[EXCLUDE].winner)
                counts["status_stable" if same else "status_reversal"] += 1
            except Tie:
                counts["status_tie"] += 1
    return dict(counts)


def historical_audit(root: Path) -> dict:
    from ..validation.runner import verify

    manifest = verify(root, DESIGN["historical_manifest"])
    sites = []
    for seed in manifest["design"]["seeds"]:
        for line in (root / str(seed) / "private/sites.jsonl").read_bytes().splitlines():
            raw = json.loads(line)
            sites.append(Site(tuple(Run(**r) for r in raw["runs"]), raw["policy"]))
    return cue_audit(sites)
