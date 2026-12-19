"""Evaluator only. Pair base prompts by site before aggregating or resampling."""

import json
from collections import Counter
from statistics import mean

from ..calibration.analysis import summary
from ..comparison.analysis import grade, usage
from ..comparison.sites import FLIP
from ..experiment.analysis import _intervals
from ..reference import ABSTAIN
from .design import CONTRASTS, EXTRA, MODELS, TASKS, VARIANTS
from .panel import verify_panel

SITES = range(1, 25)


def observations(root, rows):
    verify_panel(root)
    keys = map(json.loads, (root / "private/key.jsonl").read_bytes().splitlines())
    records = {}
    for key, row in zip(keys, rows, strict=True):
        if row["call"] != key["call"]:
            raise ValueError("unmatched response")
        raw = row["raw"]
        n = raw["input_tokens"] if row["state"] == "completed" else None
        records[key["site"], key["task"], key["variant"]] = (
            key | grade(row, key["expected"]) | dict(state=row["state"], prompt_tokens=n))
    return records


def transitions(pairs, flip=False):
    counts = Counter()
    for left, right in pairs:
        a, b = left["action"], right["action"]
        if flip:
            b = FLIP.get(b, b)
        counts["scheduled"] += 1
        counts["both_correct" if left["correct"] and right["correct"] else "gain" if right["correct"]
               else "loss" if left["correct"] else "both_unsuccessful"] += 1
        counts["valid"] += int(None not in (a, b))
        counts["same_line"] += int(a in ("A", "B") and a == b)
        counts["changed"] += int(None not in (a, b) and a != b)
        counts["both_abstain"] += int(a == b == ABSTAIN)
        counts["both_wrong_line"] += int(a in ("A", "B") and a == b and not left["correct"]
                                         and not right["correct"])
        if left["state"] == right["state"] == "completed":
            counts["completed"] += 1
            counts["completed_delta"] += int(right["correct"]) - int(left["correct"])
    result = {k: counts[k] for k in ("scheduled", "valid", "completed", "gain", "loss",
              "both_correct", "both_unsuccessful", "same_line", "changed", "both_abstain", "both_wrong_line")}
    result["unavailable"] = counts["scheduled"] - counts["valid"]
    result["completed_pp"] = (round(100 * counts["completed_delta"] / counts["completed"], 6)
                              if counts["completed"] else None)
    return result


def describe(rows):
    tokens = [r["prompt_tokens"] for r in rows if r["prompt_tokens"] is not None]
    return summary(rows) | dict(
        first_entity=sum(r["action"] == r["first"] for r in rows),
        first_option=sum(r["action"] == r["order"][0].replace("I", ABSTAIN) for r in rows),
        correct_by_target={k: sum(r["correct"] for r in rows if r["expected"] == k)
                           for k in ("A", "B", ABSTAIN)},
        mean_input_tokens=round(mean(tokens), 2) if tokens else None)


def score(root, rows):
    data = observations(root, rows)
    base, variants, changes = {}, {}, {}
    for t in TASKS:
        main = [data[i, t, "base"] for i in SITES]
        base[t] = describe(main)
        if t in ("policy", "missing"):
            base[t]["strata"] = {s: describe([r for r in main if r["stratum"] == s])
                                 for s in ("stable", "reversal")}
        variants[t] = {v: describe([data[i, t, v] for i in EXTRA]) for v in VARIANTS}
        changes[t] = {}
        for v in VARIANTS[1:]:
            pairs = [(data[i, t, "base"], data[i, t, v]) for i in EXTRA]
            changes[t][v] = transitions([(a, b) for a, b in pairs if a["expected"] != ABSTAIN], v == "entity")
            if t == "missing":
                changes[t][v]["ambiguous"] = transitions(
                    [(a, b) for a, b in pairs if a["expected"] == ABSTAIN], v == "entity")
    return dict(usage=usage(rows), base=base, matched_eight=variants, changes=changes)


def compare(small, large):
    """Assess seven matched changes and model differences. No pooling across skills."""
    models = dict(zip(MODELS, (small, large), strict=True))
    strata = {i: small[i, "missing", "base"]["stratum"] for i in SITES}

    def vector(i, v):
        def hit(d, t):
            return int(d[i, t, v]["correct"])
        vals = {f"{t}.14b-4b": hit(large, t) - hit(small, t) for t in TASKS}
        for before, after in CONTRASTS:
            name = f"{after}-{before}"
            for m, d in models.items():
                vals[f"{name}.{m}"] = hit(d, after) - hit(d, before)
            vals[f"{name}.interaction"] = vals[f"{name}.4b"] - vals[f"{name}.14b"]
        return vals

    pairs = {f"{t}.14b-4b": transitions([(small[i, t, "base"], large[i, t, "base"]) for i in SITES])
             for t in TASKS}
    for before, after in CONTRASTS:
        for m, d in models.items():
            pairs[f"{after}-{before}.{m}"] = transitions(
                [(d[i, before, "base"], d[i, after, "base"]) for i in SITES])
    values = {i: vector(i, "base") for i in SITES}
    bands = _intervals({i: tuple(d.values()) for i, d in values.items()}, strata)
    matched = {v: [vector(i, v) for i in EXTRA] for v in VARIANTS}
    contrasts = {}
    for name, result in zip(values[1], bands, strict=True):
        points = {v: 100 * mean(r[name] for r in results) for v, results in matched.items()}
        result.update(matched_eight_pp=points, spans_both_signs=min(points.values()) < 0 < max(points.values()))
        if name in pairs:
            result["pairs"] = pairs[name]
        contrasts[name] = result
    return dict(sites=len(SITES), contrasts_pp=contrasts)
