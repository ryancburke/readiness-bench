"""Private, post-run evaluation. This module is never imported by the inference worker."""

import json
from collections import Counter, defaultdict
from math import ceil
from pathlib import Path
from statistics import median

from ..experiment.analysis import describe, estimate, grade
from ..experiment.pilot import verify
from ..experiment.prompts import FACTORIAL
from ..reference import Run, Site, verified_reference
from .schedule import schedule


def distribution(numbers: list) -> dict | None:
    if not numbers:
        return None
    return {"n": len(numbers), "total": round(sum(numbers), 3),
            "min": min(numbers), "median": median(numbers),
            "p95_nearest_rank": sorted(numbers)[ceil(.95 * len(numbers)) - 1], "max": max(numbers)}


def measures(pilot: Path, records: list[dict]) -> dict:
    """Apply the exact frozen contract and preserve all unsuccessful slots."""
    verify(pilot)
    keys = {k["id"]: k for k in map(json.loads, (pilot / "private/answers.jsonl").read_bytes().splitlines())}
    sites = {s["number"]: s for s in map(json.loads, (pilot / "private/sites.jsonl").read_bytes().splitlines())}
    refs = {i: verified_reference(Site(tuple(Run(**r) for r in site["site"]["runs"]), site["site"]["policy"]))
            for i, site in sites.items()}
    policy_groups = defaultdict(list)
    comparisons = defaultdict(Counter)
    issues, observations, latencies, inputs, outputs, memory = [], [], [], [], [], []
    labels, finishes = Counter(), Counter()
    by_arm = defaultdict(list)
    usage = defaultdict(lambda: defaultdict(list))
    site_rows = defaultdict(list)
    capped = []
    for call, record in zip(schedule(pilot), records, strict=True):
        if any(record[k] != v for k, v in call.items() if k != "prompt"):
            raise ValueError("unpaired recording")
        key = keys[record["id"]]
        state, raw = record["state"], record["raw"]
        if state == "completed":
            response = raw["response"]
            entry = {"response": response["text"]}
            finishes[response["finish"]] += 1
            memory.append(response["peak_bytes"])
            inputs.append(raw["input_tokens"])
            outputs.append(raw["output_tokens"])
            for name in ("input_tokens", "output_tokens", "latency_ms"):
                usage[key["condition"]][name].append(raw[name])
            if response["finish"] == "length":
                capped.append(record["id"])
        elif state in ("interrupted", "failed"):
            entry = {"error": state}
        elif state == "missing":
            entry = None
        else:
            raise ValueError("unknown attempt state")
        if raw and raw["latency_ms"] is not None:
            latencies.append(raw["latency_ms"])
        row = grade(key, 1, entry)
        observations.append(row)
        site_rows[row.site].append(row)
        labels[row.action if row.action is not None else row.outcome] += 1
        by_arm["steps" if FACTORIAL[row.condition].guided else "goal"].append(row.success)
        site = sites[row.site]
        policy_groups[row.stratum + "/" + site["site"]["policy"]].append(row)
        for label, guess in {"always_a": "A", "always_b": "B",
                             "ignore_policy_all": refs[row.site]["all"].winner,
                             "ignore_policy_normal_only": refs[row.site]["exclude"].winner,
                             **site["shortcuts"]}.items():
            comparisons[label]["correct"] += int(guess == row.expected)
            comparisons[label]["same_action"] += int(guess == row.action)
            comparisons[label]["model_only_correct"] += int(row.success and guess != row.expected)
            comparisons[label]["control_only_correct"] += int(not row.success and guess == row.expected)
        if not row.success:
            issues.append({"id": record["id"], "state": state, "outcome": row.outcome})
    stats = describe(observations)
    # This pilot has no hidden, repeated or safety-probe cases.
    stats.pop("hidden_factorial")
    stats.pop("repeat_consistency")
    strata = defaultdict(list)
    for row in observations:
        strata[row.stratum].append(row)
    return {
        **stats, "guidance_supplied": estimate(observations),
        "guidance_counts": {k: {"correct": sum(v), "scheduled": len(v)} for k, v in by_arm.items()},
        "by_stratum": {k: {"sites": len({r.site for r in rows}), "scheduled": len(rows),
                           "correct": sum(r.success for r in rows)} for k, rows in strata.items()},
        "stratum_and_policy": {k: {"sites": len({r.site for r in rows}), "scheduled": len(rows),
                                    "correct": sum(r.success for r in rows)} for k, rows in policy_groups.items()},
        "sites_by_correct_out_of_four": dict(Counter(str(sum(r.success for r in rows))
                                                     for rows in site_rows.values())),
        "action_or_unavailable": dict(labels), "finish_reasons": dict(finishes), "length_capped": capped,
        "descriptive_controls": {k: dict(v) for k, v in comparisons.items()},
        "usage_by_completed_condition": {k: {name: distribution(v) for name, v in fields.items()}
                                         for k, fields in usage.items()},
        "issues": issues, "input_tokens_completed": distribution(inputs),
        "output_tokens_completed": distribution(outputs), "latency_ms_recorded": distribution(latencies),
        "worker_peak_bytes_observed": max(memory, default=None),
        "reasoning_tokens": None, "energy": None, "measured_cost": None,
        "interpretation": "Development only. All cases are solvable. Human review pending. No model comparison.",
    }
