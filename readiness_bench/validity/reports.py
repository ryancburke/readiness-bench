"""Aggregate exact actions without treating eight prompts as independent sites."""

import csv
import io
from collections import Counter, defaultdict
from itertools import product

from ..scoring import CORRECT, OUTCOMES, classify
from .evaluation import Trial
from .generation import DESIGN, DISTRIBUTIONS


def csv_bytes(rows: list[dict]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def shortcut_rows(trials: list[Trial]) -> list[dict]:
    """Seed and pooled estimates, including all 16 stratum-by-condition cells."""
    counts = defaultdict(Counter)
    for t in trials:
        k = t.key
        visibility = "supplied" if k.supplied else "withheld"
        conditions = [
            ("all", "all", "all"),
            ("all", visibility, "all"),
            (k.layout, visibility, "guided" if k.guided else "unguided"),
        ]
        outcomes = {name: classify(k.expected, {"response": action}) for name, action in t.actions.items()}
        for seed, group, cell in product((str(t.seed), "pooled"), ("all", k.stratum), conditions):
            for name, outcome in outcomes.items():
                counts[t.distribution, seed, group, *cell, name][outcome] += 1
    rows = []
    for (arm, seed, group, layout, policy, guidance, method), tally in sorted(counts.items()):
        n = tally.total()
        correct = sum(tally[key] for key in CORRECT)
        rows.append({
            "distribution": arm, "seed": seed, "stratum": group, "layout": layout,
            "policy": policy, "guidance": guidance, "strategy": method, "scheduled": n,
            "correct": correct, "success_pct": round(100 * correct / n, 6),
            **{name: tally[name] for name in OUTCOMES},
        })
    return rows


def review(shortcuts: list[dict], cues: list[dict]) -> dict:
    summary = {(r["distribution"], r["seed"], r["policy"], r["strategy"]): r
               for r in shortcuts if r["stratum"] == r["layout"] == r["guidance"] == "all"}
    for method, count in (("mean/abstain", 184), ("energy/abstain", 172), ("ratio/agree", 240)):
        row = summary["phase1", "pooled", "all", method]
        if (row["correct"], row["scheduled"]) != (count, 240):
            raise ValueError(f"Phase 1 regression for {method}")
    differences = {}
    seeds = [str(seed) for seed in DESIGN["development_seeds"]]
    for name in ("mean", "energy", "lowest-production", "peak"):
        deltas = {}
        for seed in seeds + ["pooled"]:
            a, b = [summary[arm, seed, "supplied", f"{name}/abstain"] for arm in DISTRIBUTIONS]
            deltas[seed] = round(100 * (a["correct"] / a["scheduled"] - b["correct"] / b["scheduled"]), 6)
        differences[name] = {
            "reference_minus_challenge_pp": deltas,
            "positive_seeds": sum(deltas[seed] > 0 for seed in seeds),
        }
    flags = [r for r in cues if r["seed"] == "pooled" and r["flag"]]
    return {
        "source": "deterministic strategies on synthetic prompts only",
        "supplied_policy": differences,
        "discrimination_pass": all(differences[m]["reference_minus_challenge_pp"]["pooled"] >= 5
                                   and differences[m]["positive_seeds"] >= 4 for m in ("mean", "energy")),
        "nuisance_flags": [r for r in flags if r["kind"] == "nuisance"],
        "magnitude_flags": [r for r in flags if r["kind"] == "magnitude"],
    }
