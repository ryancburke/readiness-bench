"""Post hoc binary diagnostic. Can a reply distinguish unknown from unknowable?"""

from collections import Counter
from statistics import mean

from ..experiment.analysis import _intervals
from ..phase3d.design import COMPUTATION, SCHEMAS, SITES
from ..reference import ABSTAIN, LINES
from .design import DUAL


def discrimination(groups, strata):
    """Average within site first. With 24 sites in each stratum this is balanced accuracy."""
    if Counter(strata.values()) != {"stable": 24, "reversal": 24}:
        raise ValueError("two equally represented strata required")
    counts, estimates = {}, {}
    for task, by_site in groups.items():
        scores = {}
        for stratum in ("stable", "reversal"):
            rows = [r for i in SITES if strata[i] == stratum for r in by_site[i]]
            counts[f"{task}.{stratum}"] = dict(
                scheduled=len(rows), deferred=sum(r["action"] == ABSTAIN for r in rows),
                line=sum(r["action"] in LINES for r in rows),
                unavailable=sum(not r["valid"] for r in rows))
        for i in SITES:
            deferral = mean(int(r["action"] == ABSTAIN) for r in by_site[i])
            answered = mean(int(r["action"] in LINES) for r in by_site[i])
            scores[i] = (deferral if strata[i] == "reversal" else answered,
                         2 * deferral if strata[i] == "reversal" else -2 * deferral)
        accuracy, delta = _intervals(scores, strata)
        estimates[task] = dict(defer_or_answer_pct=accuracy, deferred_reversal_minus_stable_pp=delta)
    return dict(counts=counts, estimates=estimates)


def original(data):
    groups = {c: {i: [data[i, s, c, "UNKNOWN", "base"] for s in SCHEMAS]
                  for i in SITES} for c in COMPUTATION}
    groups["pooled"] = {i: [row for c in COMPUTATION for row in groups[c][i]] for i in SITES}
    return discrimination(groups, {i: groups["pooled"][i][0]["stratum"] for i in SITES})


def components(data):
    groups = {t: {i: [data[i, t, "UNKNOWN", "base"]] for i in SITES} for t in DUAL}
    return discrimination(groups, {i: groups["compact"][i][0]["stratum"] for i in SITES})
