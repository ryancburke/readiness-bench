"""Offline within-site contrasts and response stability for the fixed question."""

import json
from itertools import product
from statistics import mean

from ..comparison.analysis import grade, usage
from ..experiment.analysis import _intervals
from ..phase3c.analysis import describe, transitions
from ..reference import ABSTAIN
from .design import CELLS, COMPUTATION, EXTRA, MODELS, RULES, SCHEMAS, SITES, VARIANTS
from .panel import verify_panel

KNOWN = RULES[:2]


def observations(root, rows):
    verify_panel(root)
    keys = map(json.loads, (root / "private/key.jsonl").read_bytes().splitlines())
    data = {}
    for k, row in zip(keys, rows, strict=True):
        if k["call"] != row["call"]:
            raise ValueError("unmatched response")
        raw = row["raw"]
        n = raw["input_tokens"] if row["state"] == "completed" else None
        cell = k["schema"], k["compute"], k["rule"]
        data[k["site"], *cell, k["variant"]] = (
            k | grade(row, k["expected"]) | dict(state=row["state"], prompt_tokens=n))
    return data


def triads(data, schema, compute, sites, variant):
    result = {}
    for stratum in ("stable", "reversal"):
        groups = [[data[i, schema, compute, r, variant] for r in RULES] for i in sites
                  if data[i, schema, compute, "UNKNOWN", variant]["stratum"] == stratum]
        result[stratum] = dict(
            sites=len(groups),
            both_known_correct=sum(a["correct"] and b["correct"] for a, b, _ in groups),
            all_three_correct=sum(all(r["correct"] for r in g) for g in groups),
            same_line_under_both=sum(a["action"] in ("A", "B") and a["action"] == b["action"]
                                     for a, b, _ in groups),
            unknown=describe([g[-1] for g in groups]))
    return result


def score(root, rows):
    data = observations(root, rows)
    base, variants, changes, pairs = {}, {}, {}, {}
    for cell in CELLS:
        name = ".".join(cell)
        main = [data[i, *cell, "base"] for i in SITES]
        base[name] = describe(main) | {"strata": {
            s: describe([r for r in main if r["stratum"] == s]) for s in ("stable", "reversal")}}
        variants[name] = {v: describe([data[i, *cell, v] for i in EXTRA]) for v in VARIANTS}
        changes[name] = {}
        for v in VARIANTS[1:]:
            alt = [(data[i, *cell, "base"], data[i, *cell, v]) for i in EXTRA]
            changes[name][v] = transitions([(a, b) for a, b in alt if a["expected"] != ABSTAIN], v == "entity")
            if cell[-1] == "UNKNOWN":
                changes[name][v]["ambiguous"] = transitions(
                    [(a, b) for a, b in alt if a["expected"] == ABSTAIN], v == "entity")
        s, c, r = cell
        for before in (("coded", c, r), (s, "raw", r), (s, "resolved", r), (s, c, "UNKNOWN")):
            if cell == before or (before[1] == "resolved" and c == "raw"):
                continue
            key = name + " minus " + ".".join(before)
            pairs[key] = transitions([(data[i, *before, "base"], data[i, *cell, "base"]) for i in SITES])
    worlds = {f"{s}.{c}": triads(data, s, c, SITES, "base") for s, c in product(SCHEMAS, COMPUTATION)}
    return dict(usage=usage(rows), base=base, worlds=worlds, paired_changes=pairs,
                matched_eight=variants, changes=changes)


def effects(hit):
    """Average policy twins before making any between-model comparison."""
    def known(s, c):
        return (hit(s, c, "ALL") + hit(s, c, "NORMAL")) / 2

    levels = {c: mean(known(s, c) for s in SCHEMAS) for c in COMPUTATION}
    semantic = {c: known("named", c) - known("coded", c) for c in COMPUTATION}
    knowledge = {(s, c): known(s, c) - hit(s, c, "UNKNOWN") for s, c in product(SCHEMAS, COMPUTATION)}
    return {
        "named-coded": mean(semantic.values()),
        "resolved-raw": levels["resolved"] - levels["raw"],
        "rates-resolved": levels["rates"] - levels["resolved"],
        "rates-raw": levels["rates"] - levels["raw"],
        "supplied-unknown": mean(knowledge.values()),
        "semantic_by_computation": semantic["rates"] - semantic["raw"],
        "knowledge_by_schema": mean(knowledge["named", c] - knowledge["coded", c] for c in COMPUTATION),
        "knowledge_by_computation": mean(knowledge[s, "rates"] - knowledge[s, "raw"] for s in SCHEMAS),
    }


def compare(small, large):
    models = dict(zip(MODELS, (small, large), strict=True))
    strata = {i: small[i, *CELLS[0], "base"]["stratum"] for i in SITES}

    def vector(i, v):
        hits = {m: {cell: int(d[i, *cell, v]["correct"]) for cell in CELLS} for m, d in models.items()}
        out = {".".join(cell) + ".14b-4b": hits["14b"][cell] - hits["4b"][cell] for cell in CELLS}
        by_model = {m: effects(lambda *cell: h[cell]) for m, h in hits.items()}
        for name, gain in by_model["4b"].items():
            out[name + ".4b"] = gain
            out[name + ".14b"] = by_model["14b"][name]
            out[name + ".interaction"] = gain - by_model["14b"][name]
        out["substitution"] = mean(hits["14b"]["coded", "raw", r] - hits["4b"]["named", "rates", r]
                                   for r in KNOWN)
        return out

    pairs = {".".join(c) + ".14b-4b": transitions([(small[i, *c, "base"], large[i, *c, "base"])
                                                    for i in SITES]) for c in CELLS}
    pairs["substitution"] = transitions([(small[i, "named", "rates", r, "base"],
                                          large[i, "coded", "raw", r, "base"])
                                         for i in SITES for r in KNOWN])
    values = {i: vector(i, "base") for i in SITES}
    bands = _intervals({i: tuple(d.values()) for i, d in values.items()}, strata)
    matched = {v: [vector(i, v) for i in EXTRA] for v in VARIANTS}
    contrasts = {}
    for name, result in zip(values[1], bands, strict=True):
        points = {v: round(100 * mean(r[name] for r in rows), 6) for v, rows in matched.items()}
        result.update(matched_eight_pp=points, spans_both_signs=min(points.values()) < 0 < max(points.values()))
        if name in pairs:
            result["pairs"] = pairs[name]
        contrasts[name] = result
    return dict(sites=len(SITES), contrasts_pp=contrasts)
