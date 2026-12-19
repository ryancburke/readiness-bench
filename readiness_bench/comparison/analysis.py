"""Scoring occurs after the worker has closed. Every scheduled call counts."""

import json
from collections import Counter
from statistics import mean

from ..calibration.analysis import parse, reference, summary
from ..calibration.panel import ARMS, cases as controls, schedule as calibration
from ..experiment.analysis import _intervals
from ..label_swap.analysis import paired, targets
from ..label_swap.panel import schedule as swaps
from ..local.report import distribution
from ..reference import ABSTAIN, ALL, EXCLUDE
from ..scoring import CORRECT, classify
from .panel import VARIANTS, verify_panel
from .sites import EXTRA, FLIP, cases, intensities, join, totals
from .views import SCHEMAS


def grade(row, expected, contract="label"):
    state, raw = row["state"], row["raw"]
    action = None
    if state == "completed":
        action = parse(raw["response"]["text"], contract)
        record = {"response": action}
    else:
        record = None if state == "missing" else {"error": state}
    outcome = classify(expected, record)
    return dict(correct=outcome in CORRECT, valid=action is not None, action=action, outcome=outcome,
                finish=raw["response"]["finish"] if state == "completed" else state,
                tokens=raw["output_tokens"] if state == "completed" else 0)


def interface_score(rows):
    expected = {k: reference(k, body) for k, body in controls().items()}
    arms = {k: {} for k in ARMS}
    for c, row in zip(calibration(), rows[:60], strict=True):
        arm, case = c["arm"], c["case"]
        arms[arm][case] = grade(row, expected[case], ARMS[arm][2])
    stats = {}
    for arm, mapping in arms.items():
        stats[arm] = summary(list(mapping.values()))
        groups = {g: summary([v for k, v in mapping.items() if k.startswith(g)])
                  for g in ("copy", "compare", "ratio")}
        stats[arm]["groups"] = groups
        stats[arm]["passes"] = (stats[arm]["valid"] == 12 and stats[arm]["finishes"].get("stop") == 12
                                 and groups["copy"]["correct"] == 3 and groups["compare"]["correct"] >= 2)
    answers = targets()
    items = {(c["case"], c["swapped"]): grade(r, answers[c["case"], c["swapped"]])
             for c, r in zip(swaps(), rows[60:], strict=True)}
    return {"calibration": stats, "last_32_pass": stats["last-32"]["passes"],
            "swap": {**summary(list(items.values())),
                     **paired({k: v["action"] for k, v in items.items()}, answers)}}


def usage(rows):
    completed = [row["raw"] for row in rows if row["state"] == "completed"]
    return {"states": dict(Counter(r["state"] for r in rows)),
            "peak_bytes": max((r["response"]["peak_bytes"] for r in completed), default=None),
            **{name: distribution([r[name] for r in completed])
               for name in ("input_tokens", "output_tokens", "latency_ms")}}


def observations(root, rows):
    verify_panel(root)
    keys = map(json.loads, (root / "private/key.jsonl").read_bytes().splitlines())
    data = {}
    for k, r in zip(keys, rows, strict=True):
        if r["call"] != k["call"]:
            raise ValueError("answer order mismatch")
        data[k["site"], k["view"], k["variant"]] = k | grade(r, k["expected"])
    return data


def transitions(data, sites, before, after):
    table = Counter()
    for i in sites:
        left, right = data[i, *before], data[i, *after]
        a, b = left["action"], right["action"]
        if after[1] == "entity":
            b = FLIP.get(b, b)
        table["both_correct" if left["correct"] and right["correct"] else "gain" if right["correct"]
              else "loss" if left["correct"] else "both_unsuccessful"] += 1
        table["valid_pairs"] += int(None not in (a, b))
        table["same_physical_choice"] += int(a in "AB" and a == b) if a is not None else 0
        table["action_changed"] += int(None not in (a, b) and a != b)
    return dict(table, scheduled=len(sites))


def winner(values, high=True):
    if values["A"] == values["B"]:
        return ABSTAIN
    return (max if high else min)(values, key=values.get)


def shortcuts(data):
    counts = Counter()
    for case in cases():
        k = data[case.slot, "R0", "base"]
        runs, rule = join(case.main), case.main.rule
        amounts = totals(runs, rule)
        labels = {"always_A": "A", "always_B": "B", "first_entity": k["first"],
                  "first_option": k["order"][0].replace("I", ABSTAIN),
                  "include_all": winner(intensities(runs, ALL)),
                  "exclude_all_changeovers": winner(intensities(runs, EXCLUDE)),
                  "ignore_dates": winner(intensities(join(case.main, fixed=True), rule)),
                  "most_kwh": winner({l: v[1] for l, v in amounts.items()}),
                  "least_kg": winner({l: v[0] for l, v in amounts.items()}, high=False)}
        for name, label in labels.items():
            counts[name] += int(label == k["expected"])
    return dict(counts)


def panel_report(data):
    sites = range(1, 25)
    result = {}
    for view in SCHEMAS:
        for variant in ("base", "steps"):
            items = [data[i, view, variant] for i in sites]
            first_listed = sum(r["action"] == r["order"][0].replace("I", ABSTAIN) for r in items)
            first_entity = sum(r["action"] == r["first"] for r in items)
            result[f"{view}_{variant}"] = summary(items) | dict(first_option=first_listed,
                                                                 first_entity=first_entity)
    hidden, sensitivity = {}, {}
    for v in ("R0", "R2"):
        for stratum in ("stable", "reversal"):
            items = [r for (i, view, variant), r in data.items()
                     if view == v and variant == "hidden" and r["stratum"] == stratum]
            hidden[f"{v}_{stratum}"] = summary(items)
        for t in VARIANTS[1:]:
            sensitivity[f"{v}_{t}"] = transitions(data, EXTRA, (v, "base"), (v, t))
    return dict(cells=result, hidden=hidden, presentation_changes=sensitivity,
                preparation_pairs=transitions(data, sites, ("R0", "base"), ("R2", "base")),
                step_pairs={v: transitions(data, sites, (v, "base"), (v, "steps")) for v in SCHEMAS},
                shortcut_successes_out_of_24=shortcuts(data))


def compare(small, large):
    """One vector per independent site. Bootstrap paired contrasts, never individual calls."""
    def value(config, site, view, variant="base"):
        return int(config[site, view, variant]["correct"])

    def gain(config, site, variant="base"):
        return value(config, site, "R2", variant) - value(config, site, "R0", variant)

    def guidance(config, site):
        return mean(value(config, site, v, "steps") - value(config, site, v) for v in ("R0", "R1"))

    sites = range(1, 25)
    strata = {i: small[i, "R0", "base"]["stratum"] for i in sites}
    columns = {}
    for i in sites:
        cols = {}
        for name, d in (("4b", small), ("14b", large)):
            cols[name + "_R2_minus_R0"] = gain(d, i)
            cols[name + "_R1_minus_R0"] = value(d, i, "R1") - value(d, i, "R0")
            cols[name + "_R3_minus_R2"] = value(d, i, "R3") - value(d, i, "R2")
            cols[name + "_guidance"] = guidance(d, i)
        cols["preparation_4b_minus_14b"] = gain(small, i) - gain(large, i)
        cols["14b_R0_minus_4b_R2"] = value(large, i, "R0") - value(small, i, "R2")
        cols["guidance_4b_minus_14b"] = guidance(small, i) - guidance(large, i)
        for view in SCHEMAS:
            cols[f"{view}_14b_minus_4b"] = value(large, i, view) - value(small, i, view)
        columns[i] = cols
    bands = _intervals({i: tuple(c.values()) for i, c in columns.items()}, strata)
    sensitivity = {}
    for v in VARIANTS:
        values = [100 * mean(gain(d, i, v) for i in EXTRA) for d in (small, large)]
        sensitivity[v] = {"4b_gain": values[0], "14b_gain": values[1],
                          "interaction": values[0] - values[1]}
    reversed_sign = [v for v in VARIANTS[1:]
                     if sensitivity["base"]["interaction"] * sensitivity[v]["interaction"] < 0]
    return {"sites": 24, "contrasts_pp": dict(zip(columns[1], bands, strict=True)),
            "matched_eight_sites_pp": sensitivity, "sign_reversals": reversed_sign}
