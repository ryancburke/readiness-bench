"""Offline evaluation. A single cluster contains both rate tables for a factory."""

import json
from collections import Counter
from itertools import product
from statistics import mean

from ..comparison.analysis import grade, usage
from ..experiment.analysis import _intervals
from ..phase3c.analysis import describe, transitions
from ..reference import ABSTAIN
from .panel import CELLS, DIRECTIONS, EXTRA, KNOWN, PRIVATE, SITES, VARIANTS, verify_panel


def observations(root, rows) -> dict:
    verify_panel(root)
    keys = map(json.loads, (root / PRIVATE).read_bytes().splitlines())
    data = {}
    for key, row in zip(keys, rows, strict=True):
        if row["call"] != key["call"]:
            raise ValueError("unmatched response")
        n = row["raw"]["input_tokens"] if row["state"] == "completed" else None
        index = tuple(key[k] for k in ("site", "origin", "cue", "direction", "variant"))
        data[index] = key | grade(row, key["expected"]) | dict(state=row["state"], prompt_tokens=n)
    return data


def behavior(high: dict, low: dict) -> str:
    """Two correct answers require reversing the physical choice in the right direction."""
    if not (high["valid"] and low["valid"]):
        return "unavailable"
    if ABSTAIN in (high["action"], low["action"]):
        return "abstention"
    if high["correct"]:
        return "both_correct" if low["correct"] else "always_larger"
    return "always_smaller" if low["correct"] else "reversed"


def effects(data: dict, site: int, variant: str) -> dict:
    """Use a symmetric split of the two historical combinations on the fresh factorial."""
    out = {}
    for direction in (*DIRECTIONS, "joint"):
        def hit(o, c):
            tests = DIRECTIONS if direction == "joint" else (direction,)
            return int(all(data[site, o, c, d, variant]["correct"] for d in tests))

        aa, an, na, nn = [hit(o, c) for o, c in product(KNOWN, repeat=2)]
        out[f"{direction}.cue_on_ALL"] = an - aa
        out[f"{direction}.cue_on_NORMAL"] = nn - na
        out[f"{direction}.cue"] = ((an - aa) + (nn - na)) / 2
        out[f"{direction}.origin"] = ((na - aa) + (nn - an)) / 2
        out[f"{direction}.diagonal"] = nn - aa
        out[f"{direction}.interaction"] = (nn - na) - (an - aa)
    out["lower_minus_higher.cue"] = out["lower.cue"] - out["higher.cue"]
    return out


def estimates(data: dict) -> dict:
    strata = {i: data[i, "ALL", "ALL", "higher", "base"]["stratum"] for i in SITES}
    whole = {i: effects(data, i, "base") for i in SITES}
    bands = _intervals({i: tuple(d.values()) for i, d in whole.items()}, strata)
    subset = {v: [effects(data, i, v) for i in EXTRA] for v in VARIANTS}
    results = {}
    for k, band in zip(whole[SITES[0]], bands, strict=True):
        points = {v: round(100 * mean(item[k] for item in rows), 6) for v, rows in subset.items()}
        results[k] = band | dict(matched_pp=points, spans_both_signs=min(points.values()) < 0 < max(points.values()))
    return results


def score(root, rows) -> dict:
    data = observations(root, rows)
    base, changes, matched, cue_pairs, direction_pairs = {}, {}, {}, {}, {}
    for o, c, d in CELLS:
        name = f"{o}.{c}.{d}"
        base[name] = describe([data[i, o, c, d, "base"] for i in SITES])
        matched[name] = {v: describe([data[i, o, c, d, v] for i in EXTRA]) for v in VARIANTS}
        changes[name] = {v: transitions([(data[i, o, c, d, "base"], data[i, o, c, d, v])
                                         for i in EXTRA], flip=v == "entity") for v in VARIANTS[1:]}
    for o, d in product(KNOWN, DIRECTIONS):
        pairs = [(data[i, o, "ALL", d, "base"], data[i, o, "NORMAL", d, "base"]) for i in SITES]
        cue_pairs[f"{o}.{d}"] = transitions(pairs)
    for o, c in product(KNOWN, repeat=2):
        pairs = [(data[i, o, c, "higher", "base"], data[i, o, c, "lower", "base"]) for i in SITES]
        direction_pairs[f"{o}.{c}"] = dict(Counter(behavior(a, b) for a, b in pairs))
    return dict(usage=usage(rows), base=base, matched_eight=matched, presentation=changes,
                cue_pairs=cue_pairs, direction_pairs=direction_pairs, effects_pp=estimates(data))
