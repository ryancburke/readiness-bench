"""Stratified sampling with a fixed, versioned design and separate random streams."""

import json
from pathlib import Path
from random import Random

from .reference import ALL, LINES, Run, Site, Tie, python_reference, stratum

DESIGN = json.loads(Path(__file__).with_name("phase1-v1.json").read_text(encoding="utf-8"))


def _draw(rng: Random, policy: str) -> Site:
    groups = [
        (line, kind)
        for line in LINES
        for kind, count in DESIGN["runs_per_line"].items()
        for _ in range(count)
    ]
    low, high = DESIGN["kg_range"]
    weights = rng.sample(range(low, high + 1), len(groups))
    runs = [
        Run(line, kind, kg, rng.randint(*DESIGN["kwh_range"]))
        for (line, kind), kg in zip(groups, weights, strict=True)
    ]
    rng.shuffle(runs)
    return Site(tuple(runs), policy)


def generate_sites(seed: int) -> list[Site]:
    """Accept sites by stratum and all-runs winner, never by assigned-policy score."""
    rng = Random(f"{seed}:sites")
    targets = [
        (group, policy, winner)
        for group, counts in DESIGN["winner_pairs"].items()
        for policy, pairs in counts.items()
        for _ in range(pairs)
        for winner in LINES
    ]
    rng.shuffle(targets)
    sites = []
    for group, policy, winner in targets:
        for _ in range(10_000):
            site = _draw(rng, policy)
            try:
                results = python_reference(site)
            except Tie:
                continue
            if stratum(results) == group and results[ALL].winner == winner:
                sites.append(site)
                break
        else:
            raise RuntimeError(f"sampling exhausted for {group}, {policy}, {winner}")
    return sites
