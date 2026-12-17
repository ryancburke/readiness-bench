"""Private instrument checks on synthetic inputs. These are not model responses."""

from collections import Counter
from fractions import Fraction
from statistics import mean

from .reference import ALL, LINES, Results, Site, stratum


def _shortcuts(site: Site, results: Results) -> dict[str, int]:
    """How often could a simpler (incorrect) calculation pick the local winner?"""
    eligible = [r for r in site.runs if site.policy == ALL or r.kind == "N"]
    unweighted = {
        line: mean(Fraction(r.kwh, r.kg) for r in eligible if r.line == line)
        for line in LINES
    }
    truth = results[site.policy]
    winner = truth.winner
    loser = "B" if winner == "A" else "A"
    energy = {"A": truth.a_kwh, "B": truth.b_kwh}
    gap = abs(Fraction(truth.a_kwh, truth.a_kg) - Fraction(truth.b_kwh, truth.b_kg))
    return {
        "sites": 1,
        "unweighted_mean_agrees": unweighted[winner] > unweighted[loser],
        "unweighted_mean_ties": unweighted[winner] == unweighted[loser],
        "energy_total_agrees": energy[winner] > energy[loser],
        "energy_total_ties": energy[winner] == energy[loser],
        "first_eligible_line_agrees": eligible[0].line == winner,
        "gap_below_0.01_kwh_per_kg": gap < Fraction(1, 100),
    }


def diagnostics(cases: list[tuple[Site, Results]],
                lengths: dict[tuple[str, bool, bool], list[int]]) -> dict:
    groups = {name: Counter() for name in ("all", "stable", "reversal")}
    for site, results in cases:
        counts = _shortcuts(site, results)
        groups["all"].update(counts)
        groups[stratum(results)].update(counts)
    return {
        "assigned_policy_checks": groups,
        "prompt_characters": [
            {"layout": layout, "supplied": supplied, "guided": guided,
             "mean": round(mean(sizes), 3), "min": min(sizes), "max": max(sizes)}
            for (layout, supplied, guided), sizes in lengths.items()
        ],
    }
