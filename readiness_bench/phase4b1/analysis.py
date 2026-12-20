"""Frozen Phase 4B scoring on two matched frames, plus numeric reversal checks."""

import json
from collections import Counter
from itertools import product

from ..comparison.analysis import grade, usage
from ..phase3g.analysis import behavior
from ..phase4b.analysis import TRIALS, UNITS, complete, counts, paired, shortcuts
from ..reference import ABSTAIN
from .panel import DIRECTIONS, MIN_COMPLETE, MODELS, MODES, PRIVATE, verify_panel


def observations(root, rows) -> dict:
    verify_panel(root)
    keys = map(json.loads, (root / PRIVATE).read_bytes().splitlines())
    data = {}
    for key, row in zip(keys, rows, strict=True):
        if row["call"] != key["call"]:
            raise ValueError("unmatched response")
        index = key["mode"], key["table"], key["direction"], key["first"]
        data[index] = key | grade(row, key["expected"]) | dict(state=row["state"])
    return data


def numeric_pairs(data, mode, direction):
    """Fixed words, row order and options. Two sets of rates require opposite lines."""
    results = Counter()
    for i, first in product(range(1, 5), "AB"):
        a, b = [data[mode, t, direction, first] for t in (i, i + 4)]
        if a["expected"] == b["expected"] or a["order"] != b["order"] or a["gap"] != b["gap"]:
            raise ValueError("unmatched numeric pair")
        x, y = a["action"], b["action"]
        if None in (x, y):
            category = "unavailable"
        elif ABSTAIN in (x, y):
            category = "any_deferral"
        elif x == y:
            category = "same_" + x
        else:
            category = "both_correct" if a["correct"] and b["correct"] else "both_wrong"
        results[category] += 1
    return dict(results)


def summarize(data, mode) -> dict:
    items = [data[mode, i, d, f] for i in UNITS for d, f in TRIALS]
    by = {k: {str(v): counts([x for x in items if x[k] == v])
              for v in sorted({x[k] for x in items})}
          for k in ("direction", "expected", "first", "gap", "order")}
    directions, tables = Counter(), []
    for i in UNITS:
        pairs = [behavior(data[mode, i, "higher", f], data[mode, i, "lower", f]) for f in "AB"]
        directions.update(pairs)
        tables.append(dict(table=i, directions=pairs,
                           actions=[data[mode, i, d, f]["action"] for d, f in TRIALS],
                           correct=sum(data[mode, i, d, f]["correct"] for d, f in TRIALS)))
    swaps = [tuple(data[mode, i, d, f] for f in "AB") for i, d in product(UNITS, DIRECTIONS)]
    order = dict(scheduled=len(swaps), both_correct=sum(a["correct"] and b["correct"] for a, b in swaps),
                 valid=sum(a["valid"] and b["valid"] for a, b in swaps),
                 changed=sum(a["valid"] and b["valid"] and a["action"] != b["action"] for a, b in swaps))
    return dict(**counts(items), by=by, tables=tables, complete_tables=complete(data, mode),
                directions=dict(directions), row_order=order,
                numeric_pairs={d: numeric_pairs(data, mode, d) for d in DIRECTIONS})


def score(root, rows) -> dict:
    data = observations(root, rows)
    return dict(usage=usage(rows), modes={m: summarize(data, m) for m in MODES},
                plain_to_generic=paired(data, "plain", data, "generic"))


def compare(data) -> dict:
    if set(data) != set(MODELS):
        raise ValueError("both original configurations required")
    solved = {m: {k: complete(data[m], k) for k in MODES} for m in MODELS}
    eligible = {m: len(solved[m]["plain"]) >= MIN_COMPLETE for m in MODELS}
    finished = {m: all(x["state"] == "completed" for x in data[m].values()) for m in MODELS}
    changes = {m: sum(int(data[m]["generic", i, d, f]["correct"]) - int(data[m]["plain", i, d, f]["correct"])
                      for i in UNITS for d, f in TRIALS) for m in MODELS}
    return dict(complete_tables=solved, required=MIN_COMPLETE, primary_screen=eligible,
                both_primary_pass=all(eligible.values()) and all(finished.values()),
                collection_complete=finished, phase4c_authorized=False, disposition="stop_for_review",
                controls=shortcuts(data["4b"]), generic_minus_plain_calls=changes,
                difference_14b_minus_4b_calls=changes["14b"] - changes["4b"],
                paired_4b_to_14b={mode: paired(data["4b"], mode, data["14b"], mode) for mode in MODES})
