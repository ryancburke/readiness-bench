"""Score all scheduled slots. The eight rate tables are the units for the gate."""

import json
from collections import Counter
from itertools import combinations, product

from ..comparison.analysis import grade, usage
from ..phase3g.analysis import behavior
from .panel import DIRECTIONS, MIN_COMPLETE, MODELS, MODES, PRIMARY, PRIVATE, TABLES, verify_panel

UNITS = range(1, len(TABLES) + 1)
TRIALS = tuple(product(DIRECTIONS, "AB"))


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


def complete(data, mode) -> list[int]:
    return [i for i in UNITS if all(data[mode, i, d, f]["correct"] for d, f in TRIALS)]


def counts(items) -> dict:
    return dict(scheduled=len(items), correct=sum(x["correct"] for x in items),
                actions=dict(Counter(x["action"] or "unparsed" for x in items)),
                outcomes=dict(Counter(x["outcome"] for x in items)),
                finishes=dict(Counter(x["finish"] for x in items)),
                chose_first=sum(x["action"] == x["first"] for x in items))


def summarize(data, mode) -> dict:
    items = [data[mode, i, d, f] for i in UNITS for d, f in TRIALS]
    by = {k: {str(v): counts([x for x in items if x[k] == v])
              for v in sorted({x[k] for x in items})}
          for k in ("direction", "expected", "first", "gap", "order", "rule", "alias")}
    patterns, tables = Counter(), []
    for i in UNITS:
        pairs = [behavior(data[mode, i, "higher", f], data[mode, i, "lower", f]) for f in "AB"]
        patterns.update(pairs)
        tables.append(dict(table=i, directions=pairs,
                           actions=[data[mode, i, d, f]["action"] for d, f in TRIALS],
                           correct=sum(data[mode, i, d, f]["correct"] for d, f in TRIALS)))
    order_pairs = [tuple(data[mode, i, d, f] for f in "AB") for i, d in product(UNITS, DIRECTIONS)]
    order = dict(scheduled=len(order_pairs),
                 both_correct=sum(a["correct"] and b["correct"] for a, b in order_pairs),
                 valid=sum(a["valid"] and b["valid"] for a, b in order_pairs),
                 changed=sum(a["valid"] and b["valid"] and a["action"] != b["action"]
                             for a, b in order_pairs))
    return dict(**counts(items), by=by, tables=tables, complete_tables=complete(data, mode),
                directions=dict(patterns), row_order=order)


def paired(left, before, right, after) -> dict:
    matched = Counter()
    for i in UNITS:
        for d, f in TRIALS:
            a, b = left[before, i, d, f], right[after, i, d, f]
            matched["both" if a["correct"] and b["correct"] else "left_only" if a["correct"]
                    else "right_only" if b["correct"] else "neither"] += 1
            if a["valid"] and b["valid"]:
                matched["both_valid"] += 1
                matched["action_changed"] += int(a["action"] != b["action"])
    x, y = set(complete(left, before)), set(complete(right, after))
    return dict(calls=dict(matched), complete=dict(both=sorted(x & y), left_only=sorted(x - y),
                right_only=sorted(y - x), neither=sorted(set(UNITS) - x - y)))


def score(root, rows) -> dict:
    data = observations(root, rows)
    return dict(usage=usage(rows), modes={m: summarize(data, m) for m in MODES},
                wording={a + "_to_" + b: paired(data, a, data, b) for a, b in combinations(MODES, 2)})


def shortcuts(data) -> dict:
    """Deterministic controls evaluated on the same plain schedule without inference."""
    outcomes = {}
    for i in UNITS:
        for direction, first in TRIALS:
            key = data["plain", i, direction, first]
            a, b = key["order"].replace("I", "")
            choices = {"fixed_A": "A", "fixed_B": "B", "first_row": first,
                       "last_row": "B" if first == "A" else "A",
                       "earlier_option": a, "later_option": b,
                       "higher_A_lower_B": "A" if direction == "higher" else "B",
                       "higher_B_lower_A": "B" if direction == "higher" else "A",
                       "always_larger": data["plain", i, "higher", first]["expected"],
                       "always_smaller": data["plain", i, "lower", first]["expected"]}
            for name, response in choices.items():
                outcomes.setdefault(name, Counter())[i] += int(response == key["expected"])
    return {k: dict(correct=sum(x.values()), complete=sum(n == 4 for n in x.values()))
            for k, x in outcomes.items()}


def compare(data) -> dict:
    plain = {m: complete(data[m], "plain") for m in MODELS}
    eligible = {m: len(plain[m]) >= MIN_COMPLETE for m in PRIMARY}
    finished = {m: all(x["state"] == "completed" for x in data[m].values()) for m in MODELS}
    return dict(plain=plain, required=MIN_COMPLETE, primary_screen=eligible,
                collection_complete=finished, incomplete_hold=not all(finished.values()),
                both_primary_pass=all(eligible.values()), transfer_only="gemma",
                disposition="stop_for_review", phase4c_authorized=False,
                controls=shortcuts(data["4b"]),
                paired={a + "_to_" + b: {mode: paired(data[a], mode, data[b], mode) for mode in MODES}
                        for a, b in combinations(MODELS, 2)})
