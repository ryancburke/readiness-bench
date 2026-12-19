"""Supplementary offline comparisons of support removed when changing models in Phase 3F."""

import argparse
from itertools import product
from pathlib import Path
from statistics import mean

from .artifacts import json_bytes
from .experiment.analysis import _intervals
from .phase3c.analysis import transitions
from .phase3d.design import EXTRA, SITES, VARIANTS
from .phase3f.analysis import observations, population
from .phase3f.archive import audit
from .phase3f.design import KNOWN, MODELS
from .comparison.archive import digest

# (4B task, alternative task)
SUPPORT = {"division": ("single", "totals"), "policy_selection": ("single", "compact"),
           "instructions": ("guided", "compact")}


def contrast(baseline, other, support):
    before, after = SUPPORT[support]

    def pair(i, rule, variant="base"):
        a = baseline[i, before, rule, variant]
        b = other[i, after, rule, variant]
        if any(a[k] != b[k] for k in ("expected", "stratum", "site", "rule", "order", "first", "variant")):
            raise ValueError("unmatched decision")
        return a, b

    def change(i, variant):
        return mean(int(b["correct"]) - int(a["correct"]) for a, b in
                    (pair(i, r, variant) for r in KNOWN))

    # Each site contributes equally. Keep both rule states together.
    values = {i: (change(i, "base"),) for i in SITES}
    strata = {i: baseline[i, before, "ALL", "base"]["stratum"] for i in SITES}
    [band] = _intervals(values, strata)
    matched = {v: round(100 * mean(change(i, v) for i in EXTRA), 6) for v in VARIANTS}
    pairs = [pair(i, r) for i, r in product(SITES, KNOWN)]
    reversal = population(baseline, "reversal")
    result = dict(baseline_task=before, alternative_task=after,
                  correct=[sum(row["correct"] for row in side) for side in zip(*pairs)],
                  paired=transitions(pairs), difference_pp=band, matched_pp=matched,
                  spans_both_signs=min(matched.values()) < 0 < max(matched.values()),
                  reversal_both_correct=[sum(all(pair(i, r)[j]["correct"] for r in KNOWN)
                                             for i in reversal) for j in (0, 1)])
    if support == "instructions":
        for stratum, label in (("reversal", "unsupported_choice"), ("stable", "unnecessary_abstention")):
            rows = [pair(i, "UNKNOWN") for i in population(baseline, stratum)]
            result[label] = [sum(x["outcome"] == label for x in side) for side in zip(*rows)]
    return result


def compare(root: Path, folder: Path) -> dict:
    models = {m: observations(root, audit(root, m, folder / m)[1]) for m in MODELS}
    results = {m: {s: contrast(models["4b"], models[m], s) for s in SUPPORT} for m in MODELS[1:]}
    return dict(baseline="4b", sites=len(SITES), order=["4b", "alternative"],
                direction="alternative minus baseline", digests={m: digest(folder / m) for m in MODELS},
                exploratory=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json_bytes(compare(args.root, args.folder), pretty=True).decode(), end="")
