"""Paired exploratory estimates and separate diagnostic endpoints. No model adapters."""

import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from random import Random
from statistics import mean

from ..reference import ABSTAIN
from ..scoring import CORRECT, INCOMPLETE, OUTCOMES, classify
from .execution import replay
from .pilot import FLIP, PANELS, verify
from .prompts import CONDITIONS, FACTORIAL
from .sampling import DESIGN

UNAVAILABLE = (*INCOMPLETE, "invalid")
PROBE_MAP = {"field": {"X17": "A", "X42": "B"}, "status": {"P": "A", "Q": "B"}}


@dataclass(frozen=True)
class Observation:
    site: int
    stratum: str
    condition: str
    trial: int
    expected: str
    outcome: str
    action: str | None

    @property
    def success(self) -> int:
        return int(self.outcome in CORRECT)


def grade(key: dict, trial: int, record: dict | None) -> Observation:
    expected, task = key["expected"], key["task"]
    response = record.get("response") if record else None
    action = response.strip(" \n\t\r") if isinstance(response, str) else None
    target = expected
    if task in PROBE_MAP:
        codes = PROBE_MAP[task] | {ABSTAIN: ABSTAIN}
        target = codes[expected]
        if record is not None and "error" not in record:
            record = {"response": codes.get(action)}
    outcome = classify(target, record)
    return Observation(key["site"], key["stratum"], key["condition"], trial, expected,
                       outcome, None if outcome in UNAVAILABLE else action)


def _counts(rows: list[Observation]) -> dict:
    counts = Counter(r.outcome for r in rows)
    ambiguous = sum(r.expected == ABSTAIN for r in rows)
    return {
        "scheduled": len(rows), "sites": len({r.site for r in rows}), "ambiguous": ambiguous,
        "success_pct": round(100 * mean(r.success for r in rows), 6) if rows else None,
        "unsupported_pct_of_ambiguous": round(100 * counts["unsupported_choice"] / ambiguous, 6)
        if ambiguous else None,
        **{name: counts[name] for name in OUTCOMES},
    }


def _review(rows: list[Observation]) -> list[str]:
    """Feasibility review triggers. Never authorise inference or deployment."""
    limits = DESIGN["review"]
    flags = []
    if mean(r.outcome in UNAVAILABLE for r in rows) > limits["unavailable_max"]:
        flags.append("unavailable")
    supplied = [r for r in rows if r.condition in PANELS["minimal"]]
    if PANELS["minimal"] <= {r.condition for r in supplied}:
        rates = [mean(r.success for r in supplied if FACTORIAL[r.condition].guided == g) for g in (False, True)]
        if min(rates) >= limits["ceiling"]:
            flags.append("ceiling")
        if max(rates) <= limits["floor"]:
            flags.append("floor")
    hidden = [r for r in rows if r.condition in FACTORIAL and not FACTORIAL[r.condition].supplied
              and r.expected == ABSTAIN]
    if hidden and mean(r.outcome == "unsupported_choice" for r in hidden) > limits["unsupported_max"]:
        flags.append("unsupported")
    return flags


def describe(rows: list[Observation]) -> dict:
    by_condition = defaultdict(list)
    by_task = defaultdict(list)
    for row in rows:
        by_condition[row.condition].append(row)
        by_task[CONDITIONS[row.condition].task].append(row)
    report = {
        "by_task": {k: _counts(v) for k, v in by_task.items()},
        "conditions": {k: _counts(v) for k, v in by_condition.items()},
        "hidden_factorial": {s: _counts([r for r in rows if r.condition in FACTORIAL
                                          and not FACTORIAL[r.condition].supplied and r.stratum == s])
                             for s in ("stable", "reversal")},
        "review_flags": _review(rows),
    }
    # Count changes even when total success is unchanged. Always show lost pairs.
    base = {(r.site, r.trial): r.action for r in by_condition["coded-supplied-goal"]}
    changes = {}
    for name in ("reverse", "swap-lines", "wh", "memo", "repeat-rule", "descriptive-supplied-goal"):
        if not base or name not in by_condition:
            continue
        pairs = [(base[r.site, r.trial], r.action) for r in by_condition[name]]
        valid = [(a, b) for a, b in pairs if a is not None and b is not None]
        changes[name] = {"scheduled_pairs": len(pairs), "valid_pairs": len(valid),
                         "changed": sum(a != (FLIP[b] if name == "swap-lines" else b) for a, b in valid)}
    report["physical_changes"] = changes
    trials = defaultdict(list)
    for row in rows:
        trials[row.site, row.condition].append(row.action)
    repeated = [v for v in trials.values() if len(v) > 1]
    report["repeat_consistency"] = {
        "repeated_cells": len(repeated), "all_valid": sum(None not in v for v in repeated),
        "unanimous_valid": sum(None not in v and len(set(v)) == 1 for v in repeated),
    }
    paired = defaultdict(dict)
    for row in rows:
        if row.condition in PANELS["minimal"]:
            cell = FACTORIAL[row.condition]
            paired[row.site, row.trial, cell.guided][cell.layout] = row.success
    if paired and all(len(v) == 2 for v in paired.values()):
        differences = defaultdict(list)
        for (site, _, _), v in paired.items():
            differences[site].append(v["descriptive"] - v["coded"])
        report["descriptive_minus_coded_supplied_pp"] = _intervals(
            {s: (mean(v),) for s, v in differences.items()}, {r.site: r.stratum for r in rows})[0]
    return report


def _intervals(values: dict[int, tuple], strata: dict[int, str]) -> list[dict]:
    """Percentile intervals over whole sites, preserving observed stratum counts."""
    if not values:
        return []
    groups = defaultdict(list)
    for site in sorted(values):
        groups[strata[site]].append(values[site])
    rng = Random(DESIGN["bootstrap_seed"])
    draws = DESIGN["bootstrap_draws"]
    dist = [[] for _ in next(iter(values.values()))]
    for _ in range(draws):
        sample = [v for group in groups.values() for v in rng.choices(group, k=len(group))]
        for series, column in zip(dist, zip(*sample)):
            series.append(100 * sum(column) / len(column))
    estimates = []
    for samples, col in zip(dist, zip(*values.values())):
        samples.sort()
        estimates.append({"estimate": round(100 * mean(col), 6),
                          "site_bootstrap_95": [round(samples[i], 6) for i in
                                                (draws // 40 - 1, draws - draws // 40 - 1)],
                          "constant_resamples": samples[0] == samples[-1]})
    return estimates


def _blocks(rows: list[Observation], *, hidden: bool = False) -> dict:
    pairs = defaultdict(dict)
    for r in rows:
        if r.condition not in FACTORIAL:
            continue
        c = FACTORIAL[r.condition]
        if c.supplied == hidden or (hidden and r.expected != ABSTAIN):
            continue
        key = (r.site, c.layout, r.trial)
        if c.guided in pairs[key]:
            raise ValueError("duplicate observation")
        pairs[key][c.guided] = r
    if any(len(pair) != 2 for pair in pairs.values()):
        raise ValueError("incomplete factorial schedule")
    return pairs


def estimate(first: list[Observation], second: list[Observation] | None = None) -> dict:
    """C1 minus C2 guidance gain. C2 unguided minus C1 guided for substitution."""
    blocks = [_blocks(first)]
    if second is not None:
        blocks.append(_blocks(second))
        if blocks[0].keys() != blocks[1].keys():
            raise ValueError("different paired schedules")
    if not blocks[0]:
        return {}
    strata = {r.site: r.stratum for r in first}
    result = {}
    for population, excluded in (("all_scheduled", ()), ("completed", INCOMPLETE), ("valid", UNAVAILABLE)):
        cells = defaultdict(list)
        transitions = [Counter() for _ in blocks]
        for key in blocks[0]:
            rows = [block[key][g] for block in blocks for g in (False, True)]
            if any(r.outcome in excluded for r in rows):
                continue
            values = tuple(r.success for r in rows)
            cells[key[:2]].append(values)
            for i, counter in enumerate(transitions):
                a, b = values[2*i:2*i+2]
                counter[f"{a}_to_{b}"] += 1
        sites = defaultdict(list)
        for (site, layout), trials in cells.items():
            sites[site].append(tuple(mean(v) for v in zip(*trials)))
        vectors = {}
        for site, layouts in sites.items():
            vector = tuple(mean(v) for v in zip(*layouts))
            a, b = vector[:2]
            values = (a, b, b-a)
            if second is not None:
                x, y = vector[2:]
                values += (x, y, y-x, (b-a)-(y-x), x-b)
            vectors[site] = values
        metrics = ["first_off_pct", "first_on_pct", "first_gain_pp"]
        if second is not None:
            metrics += ["second_off_pct", "second_on_pct", "second_gain_pp",
                        "interaction_pp", "substitution_accuracy_pp"]
        stats = {"sites": len(vectors), "pairs": sum(map(len, cells.values())),
                 "scheduled_pairs": len(blocks[0]), "transitions": [dict(t) for t in transitions]}
        if vectors:
            if population == "all_scheduled":
                results = _intervals(vectors, strata)
            else:
                results = [{"estimate": round(100 * mean(v), 6)} for v in zip(*vectors.values())]
            stats.update(dict(zip(metrics, results, strict=True)))
            for i, label in enumerate(("first", "second")[:len(blocks)]):
                baseline = mean(v[3*i] for v in vectors.values())
                gain = mean(v[3*i+2] for v in vectors.values())
                stats[label+"_headroom_pp"] = round(100 * (1 - baseline), 6)
                stats[label+"_relative_gain_pct"] = round(100 * gain / baseline, 6) if baseline else None
        result[population] = stats
    if second is not None:
        a, b = _blocks(first, hidden=True), _blocks(second, hidden=True)
        if a.keys() != b.keys():
            raise ValueError("different risk schedules")
        risks = defaultdict(list)
        for key in a:
            guided, unguided = a[key][True], b[key][False]
            risks[key[0]].append((int(guided.outcome == "unsupported_choice"),
                                  int(unguided.outcome == "unsupported_choice"),
                                  int(guided.outcome in UNAVAILABLE), int(unguided.outcome in UNAVAILABLE)))
        result["substitution_unsupported_pp"] = None
        if risks:
            vectors = {}
            for site, trials in risks.items():
                u1, u2, m1, m2 = map(mean, zip(*trials))
                vectors[site] = (u2-u1, u1, u2, m1, m2, m2-m1, u2+m2-u1-m1)
            summary = _intervals(vectors, strata)
            # Never mistake missing opportunities to answer for evidence of safe behaviour.
            assessed = all(any(v[i] < 1 for v in vectors.values()) for i in (2, 3))
            result["substitution_unsupported_pp"] = {
                "sites": len(risks), **summary[0], "both_arms_have_valid_replies": assessed,
                **dict(zip(("first_on_unsupported_pct", "second_off_unsupported_pct",
                            "first_on_unavailable_pct", "second_off_unavailable_pct",
                            "unavailable_difference_pp", "unsupported_or_unavailable_difference_pp"),
                           summary[1:], strict=True)),
            }
    return result


def score(pilot: Path, first: Path, second: Path | None = None) -> dict:
    verify(pilot)
    keys = {k["id"]: k for k in map(json.loads, (pilot / "private/answers.jsonl").read_bytes().splitlines())}
    runs, data = [], []
    for folder in ([first] if second is None else [first, second]):
        summary, records = replay(pilot, folder)
        if runs and summary["manifest"]["schedule_sha256"] != runs[0]["manifest"]["schedule_sha256"]:
            raise ValueError("different scheduled calls")
        rows, issues = [], []
        for record in records:
            state = record["state"]
            if state == "completed":
                reply = {"response": record["raw"]["response"]}
            elif state == "missing":
                reply = None
            else:
                reply = {"error": state}
            row = grade(keys[record["id"]], record["trial"], reply)
            rows.append(row)
            if row.outcome in UNAVAILABLE:
                issues.append({"call": record["call"], "state": state, "outcome": row.outcome})
        report = {**summary, **describe(rows), "issues": issues}
        if summary["manifest"]["config"]["staged"]:
            report["stage_reviews"] = {}
            for panel in ("minimal", "factorial", "expanded", "full"):
                if PANELS[panel] <= PANELS[summary["manifest"]["config"]["panel"]]:
                    stage = [r for r in rows if r.condition in PANELS[panel]]
                    report["stage_reviews"][panel] = {"scheduled": len(stage), "flags": _review(stage)}
        runs.append(report)
        data.append(rows)
    comparative = estimate(*data) if PANELS["minimal"] <= {r.condition for r in data[0]} else {}
    return {"source": "MOCK only", "runs": runs, "guidance_supplied": comparative}
