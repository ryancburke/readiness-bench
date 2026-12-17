"""Offline-only scoring of scheduled replies, plus controlled grading faults."""

import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from ..reference import ABSTAIN, Run, Site
from ..responses import parse
from ..scoring import CORRECT, OUTCOMES, classify
from ..validity.totals import Assessment, assess
from .criteria import Screen
from .sampling import DESIGN, FLIP, swap
from .schedule import Key, Observation, records


def grade_record(key: Key, site: Site, endpoint: str, record: dict | None) -> Assessment:
    if record is None or "error" in record or endpoint == "exact":
        return Assessment(classify(key.expected, record), None, None)
    if endpoint != "totals":
        raise ValueError("unknown endpoint")
    # Row order does not affect the sums. Line names do.
    visible_site = Site(swap(site.runs), site.policy) if key.swapped else site
    return assess(record["response"], visible_site, key.supplied)


def score(root: Path, path: Path, endpoint: str, *, review: bool = False) -> dict:
    """The CLI verifies the study manifest before invoking this scorer."""
    sites = {}
    keys = {}
    selected = None
    if review:
        if endpoint != "totals":
            raise ValueError("the review packet uses the totals contract")
        selected = {row["id"] for row in records(root / "review/prompts.jsonl")}
    for seed in DESIGN["seeds"]:
        private = root / str(seed) / "private"
        for row in records(private / "sites.jsonl"):
            sites[seed, row["arm"], row["number"]] = Site(
                tuple(Run(**r) for r in row["runs"]), row["policy"])
        for row in records(private / "keys.jsonl"):
            key = Key(**row)
            rid = row[endpoint]
            include = rid in selected if review else key.primary
            if include:
                if rid in keys:
                    raise ValueError("repeated schedule ID")
                keys[rid] = key
    if review and set(keys) != selected:
        raise ValueError("review packet does not match the schedule")
    data = path.read_bytes()
    replies = parse(data, keys)
    screen = Screen()
    outcomes, joint, issues = Counter(), Counter(), {}
    for rid, key in keys.items():
        site = sites[key.seed, key.arm, key.number]
        record = replies.records.get(rid)
        if review and record and isinstance(record.get("response"), dict):
            record = {"response": json.dumps(record["response"])}
        result = grade_record(key, site, endpoint, record)
        outcome = result.action_outcome
        outcomes[outcome] += 1
        if outcome not in CORRECT or (endpoint == "totals" and not result.totals_correct):
            issues[rid] = asdict(result)
        if endpoint == "totals":
            joint[outcome, result.totals_correct, result.consistent_with_totals] += 1
        if not review:
            screen.add(key.seed, key.number, key.population, key.order, key.swapped, outcome)
    result = {
        "endpoint": endpoint, "source": replies.source,
        "responses_sha256": hashlib.sha256(data).hexdigest(),
        "manifest_sha256": hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest(),
        "scheduled": len(keys), "outcomes": {name: outcomes[name] for name in OUTCOMES},
        "issues": issues,
    }
    if endpoint == "totals":
        result["joint"] = [
            {"action_outcome": state, "totals_correct": correct, "consistent": consistent, "n": n}
            for (state, correct, consistent), n in joint.items()
        ]
        result["correct_action_and_totals"] = sum(
            n for (state, good, _), n in joint.items() if state in CORRECT and good)
    if not review:
        result["action_screen"] = screen.report()
    return result


def simulated_screens(rows: list[Observation]) -> dict:
    names = ("ratio/agree", "ratio/abstain", "mean/abstain", "mean/agree",
             "energy/abstain", "always-a", "always-abstain")
    screens = {name: Screen() for name in names}
    for t in rows:
        k = t.key
        if k.primary:
            for name in names:
                outcome = classify(k.expected, {"response": t.actions[name]})
                screens[name].add(k.seed, k.number, k.population, k.order, k.swapped, outcome)
    return {f"MOCK/{name}": screen.report() for name, screen in screens.items()}


def fault_matrix(rows: list[Observation], replies: dict[str, str]) -> list[dict]:
    """Inject defects after prediction. No manipulated reply enters the primary audit."""
    results = Counter()
    for t in rows:
        k = t.key
        if not (k.primary and k.order == "original" and not k.swapped):
            continue
        raw = replies[k.totals]
        changed = json.loads(raw)
        for totals in changed["totals"].values():
            # Multiply all numbers by two. The action stays consistent but all totals are false.
            for line in totals.values():
                for unit in line:
                    line[unit] *= 2
        wrong = json.loads(raw)
        wrong["action"] = "A" if k.expected == ABSTAIN else FLIP[k.expected]
        tests = {
            "clean": {"response": raw},
            "wrong_totals": {"response": json.dumps(changed)},
            "wrong_action": {"response": json.dumps(wrong)},
            "abstain": {"response": json.dumps(dict(json.loads(raw), action=ABSTAIN))},
            "duplicate_key": {"response": '{"action":"A",' + raw[1:]},
            "invalid": {"response": "A because"},
            "missing": None, "failed": {"error": "simulated timeout"},
        }
        for kind, record in tests.items():
            grade = grade_record(k, t.case.site, "totals", record)
            results[k.population, kind, grade.action_outcome, grade.totals_correct,
                    grade.consistent_with_totals] += 1
    return [
        {"population": group, "control": "MOCK/" + kind, "outcome": state,
         "correct_totals": correct, "consistent": consistent, "n": n}
        for (group, kind, state, correct, consistent), n in sorted(results.items())
    ]
