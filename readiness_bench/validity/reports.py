"""Aggregate exact actions without treating eight prompts as independent sites."""

import csv
import io
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product

from ..reference import ABSTAIN
from ..scoring import CORRECT, OUTCOMES, classify
from .evaluation import Trial
from .generation import DESIGN, DISTRIBUTIONS
from .shortcuts import parse_prompt

TARGETED = ("mean", "energy", "lowest-production", "peak")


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


def margin_rows(trials: list[Trial]) -> list[dict]:
    """Once per supplied-policy site. The gap screen is an exploratory decomposition."""
    counts = defaultdict(Counter)
    for t in trials:
        r = t.supplied_result
        if r is None or t.key.layout != "coded" or t.key.guided:
            continue
        gap = abs(Fraction(r.a_kwh, r.a_kg) - Fraction(r.b_kwh, r.b_kg))
        band = "close" if gap <= Fraction(DESIGN["close_gap_hundredths"], 100) else "wider"
        for group, method in product(("all", t.key.stratum), TARGETED):
            decision = t.actions[f"{method}/abstain"]
            counts[t.distribution, group, band, method][classify(r.winner, {"response": decision})] += 1
    return [
        {"distribution": arm, "stratum": group, "gap": band, "method": method,
         "sites": c.total(), "correct": c["correct_choice"], "wrong": c["wrong_choice"],
         "abstain": c["unnecessary_abstention"], "success_pct": round(100 * c["correct_choice"] / c.total(), 6)}
        for (arm, group, band, method), c in sorted(counts.items())
    ]


def _coverage(trials: list[Trial]) -> dict[str, int]:
    """Require actual wrong line choices in each challenge block. Ties do not count."""
    blocks = defaultdict(Counter)
    for t in trials:
        k = t.key
        if t.distribution == "challenge" and k.supplied and k.layout == "coded" and not k.guided:
            rule = parse_prompt(t.prompt).rule
            c = blocks[t.seed, k.stratum, rule, k.expected]
            for method in TARGETED:
                c[method] += t.actions[f"{method}/abstain"] not in (k.expected, ABSTAIN)
    minima = {m: min(c[m] for c in blocks.values()) for m in TARGETED}
    if len(blocks) != 8 * len(DESIGN["development_seeds"]) or min(minima.values()) < 1:
        raise ValueError("insufficient strict counterexamples per challenge block")
    return minima


def review(trials: list[Trial], shortcuts: list[dict], cues: list[dict]) -> dict:
    summary = {(r["distribution"], r["seed"], r["policy"], r["strategy"]): r
               for r in shortcuts if r["stratum"] == r["layout"] == r["guidance"] == "all"}
    for method, count in (("mean/abstain", 184), ("energy/abstain", 172), ("ratio/agree", 240)):
        row = summary["phase1", "pooled", "all", method]
        if (row["correct"], row["scheduled"]) != (count, 240):
            raise ValueError(f"Phase 1 regression for {method}")
    differences = {}
    seeds = [str(seed) for seed in DESIGN["development_seeds"]]
    for name in TARGETED:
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
        "minimum_strict_errors_per_12_site_challenge_block": _coverage(trials),
        "supplied_policy": differences,
        "discrimination_pass": all(differences[m]["reference_minus_challenge_pp"]["pooled"] >= 5
                                   and differences[m]["positive_seeds"] >= 4 for m in ("mean", "energy")),
        "nuisance_flags": [r for r in flags if r["kind"] == "nuisance"],
        "magnitude_flags": [r for r in flags if r["kind"] == "magnitude"],
    }
