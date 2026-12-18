"""Offline matched scoring. Factory is the sampling unit across all tasks and models."""

import json
from itertools import combinations, product
from statistics import mean

from ..comparison.analysis import grade, usage
from ..experiment.analysis import _intervals
from ..phase3c.analysis import describe, transitions
from ..phase3d.design import EXTRA, RULES, SITES, VARIANTS
from ..reference import ABSTAIN
from .deferral import components
from .design import CELLS, CONTRASTS, DUAL, KNOWN, MODELS, TASKS
from .history import triads
from .panel import verify_panel


def observations(root, rows):
    verify_panel(root)
    keys = map(json.loads, (root / "private/key.jsonl").read_bytes().splitlines())
    data = {}
    for key, row in zip(keys, rows, strict=True):
        if row["call"] != key["call"]:
            raise ValueError("unmatched response")
        n = row["raw"]["input_tokens"] if row["state"] == "completed" else None
        index = key["site"], key["task"], key["rule"], key["variant"]
        data[index] = key | grade(row, key["expected"]) | dict(state=row["state"], prompt_tokens=n)
    return data


def population(data, stratum=None):
    return [i for i in SITES if not stratum or data[i, "compact", "ALL", "base"]["stratum"] == stratum]


def score(root, rows):
    d = observations(root, rows)
    cells, changes, known, paired, worlds = {}, {}, {}, {}, {}
    for t, r in CELLS:
        name = f"{t}.{r}"
        cells[name] = describe([d[i, t, r, "base"] for i in SITES])
        changes[name] = {}
        for v in VARIANTS[1:]:
            pairs = [(d[i, t, r, "base"], d[i, t, r, v]) for i in EXTRA]
            changes[name][v] = transitions([(a, b) for a, b in pairs if a["expected"] != ABSTAIN], v == "entity")
            if r == "UNKNOWN":
                changes[name][v]["ambiguous"] = transitions(
                    [(a, b) for a, b in pairs if a["expected"] == ABSTAIN], v == "entity")
    for t in TASKS:
        main = [d[i, t, r, "base"] for i, r in product(SITES, KNOWN)]
        known[t] = describe(main) | dict(
            correct_in_every_presentation=sum(all(d[i, t, r, v]["correct"] for v in VARIANTS)
                                              for i, r in product(EXTRA, KNOWN)),
            presentation_denominator=len(EXTRA) * len(KNOWN))
    for before, after in CONTRASTS:
        paired[f"{after}-{before}"] = transitions([
            (d[i, before, r, "base"], d[i, after, r, "base"]) for i, r in product(SITES, KNOWN)])
    for s in ("stable", "reversal"):
        group = population(d, s)
        paired[f"guided-compact.UNKNOWN.{s}"] = transitions([
            (d[i, "compact", "UNKNOWN", "base"], d[i, "guided", "UNKNOWN", "base"]) for i in group])
        separate = [(i, r) for i, r in product(group, KNOWN)
                    if d[i, "route", r, "base"]["correct"] and d[i, "single", r, "base"]["correct"]]
        worlds[s] = dict(
            sites=len(group),
            both_known_correct={t: sum(all(d[i, t, r, "base"]["correct"] for r in KNOWN)
                                       for i in group) for t in TASKS},
            route_and_single_correct=len(separate),
            also_joint_correct={t: sum(d[i, t, r, "base"]["correct"] for i, r in separate) for t in DUAL},
            **{t: triads([[d[i, t, r, "base"] for r in RULES] for i in group]) for t in DUAL})
    return dict(usage=usage(rows), base=cells, known=known, presentation=changes, pairs=paired,
                policy=worlds, decision_to_defer=components(d))


def endpoints(data, i, variant, conditional):
    def hit(t, r):
        return int(data[i, t, r, variant]["correct"])

    if conditional:
        vals = {f"{t}.unknown": hit(t, "UNKNOWN") for t in DUAL}
        vals["guided-compact.unknown"] = vals["guided.unknown"] - vals["compact.unknown"]
        for t in DUAL:
            vals[f"{t}.both"] = hit(t, "ALL") * hit(t, "NORMAL")
            vals[f"{t}.all_three"] = vals[f"{t}.both"] * hit(t, "UNKNOWN")
        return vals
    vals = {t: mean(hit(t, r) for r in KNOWN) for t in TASKS}
    vals.update({f"{b}-{a}": vals[b] - vals[a] for a, b in CONTRASTS})
    return vals


def compare(models):
    if set(models) != set(MODELS):
        raise ValueError("requires all three configurations")
    strata = {i: models["4b"][i, "compact", "ALL", "base"]["stratum"] for i in SITES}
    out = {}
    for s in (None, "stable", "reversal"):
        group = population(models["4b"], s)

        def vector(i, variant):
            by_model = {m: endpoints(models[m], i, variant, bool(s)) for m in MODELS}
            items = {}
            for name in by_model["4b"]:
                for m in MODELS:
                    items[f"{name}.{m}"] = by_model[m][name]
                for left, right in combinations(MODELS, 2):
                    items[f"{name}.{right}-{left}"] = by_model[right][name] - by_model[left][name]
            return items

        values = {i: vector(i, "base") for i in group}
        bands = _intervals({i: tuple(d.values()) for i, d in values.items()}, strata)
        subset = {v: [vector(i, v) for i in EXTRA if i in group] for v in VARIANTS}
        results = {}
        for k, band in zip(values[group[0]], bands, strict=True):
            points = {v: round(100 * mean(item[k] for item in rows), 6) for v, rows in subset.items()}
            results[k] = band | dict(matched_pp=points, spans_both_signs=min(points.values()) < 0 < max(points.values()))
        out[s or "supplied"] = dict(sites=len(group), matched_sites=len(subset["base"]), estimates=results)
    return dict(contrasts_pp=out)
