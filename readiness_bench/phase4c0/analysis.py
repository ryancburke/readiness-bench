"""Frozen Phase 4B scoring on two matched frames, plus numeric reversal checks."""

import json
from ..comparison.analysis import grade, usage
from ..phase4b.analysis import TRIALS, UNITS, complete, paired, shortcuts
from ..phase4b1.analysis import summarize
from .panel import MIN_COMPLETE, MODELS, MODES, PRIVATE, verify_panel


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


def score(root, rows) -> dict:
    data = observations(root, rows)
    return dict(usage=usage(rows), modes={m: summarize(data, m) for m in MODES},
                plain_to_generic=paired(data, "plain", data, "generic"))


def compare(data) -> dict:
    if set(data) != set(MODELS):
        raise ValueError("both frozen configurations required")
    solved = {m: {k: complete(data[m], k) for k in MODES} for m in MODELS}
    eligible = {m: len(solved[m]["plain"]) >= MIN_COMPLETE for m in MODELS}
    finished = {m: all(x["state"] == "completed" for x in data[m].values()) for m in MODELS}
    changes = {m: sum(int(data[m]["generic", i, d, f]["correct"]) - int(data[m]["plain", i, d, f]["correct"])
                      for i in UNITS for d, f in TRIALS) for m in MODELS}
    return dict(complete_tables=solved, required=MIN_COMPLETE, primary_screen=eligible,
                both_primary_pass=all(eligible.values()) and all(finished.values()),
                collection_complete=finished, phase4c1_authorized=False, disposition="stop_for_review",
                controls=shortcuts(data["4b"]), generic_minus_plain_calls=changes,
                difference_9b_minus_4b_calls=changes["9b"] - changes["4b"],
                paired_4b_to_9b={mode: paired(data["4b"], mode, data["9b"], mode) for mode in MODES})
