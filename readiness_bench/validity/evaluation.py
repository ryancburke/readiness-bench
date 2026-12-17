"""Run text-only baselines, then join and validate the private schedule."""

import json
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass
from itertools import product
from pathlib import Path

from ..artifacts import Answer, json_bytes, jsonl, write_new
from ..prompts import CONDITIONS, render
from ..reference import (
    ACTIONS, ALL, LINES, POLICIES, Result, Run, Site, expected_action, stratum, verified_reference,
)
from .generation import DESIGN, STRATA
from .shortcuts import parse_prompt


@dataclass(frozen=True)
class Trial:
    distribution: str
    seed: int
    key: Answer
    prompt: str
    actions: dict[str, str]
    supplied_result: Result | None


def _records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def predict_file(prompts: Path, output: Path) -> None:
    records = _records(prompts)
    if any(set(row) != {"id", "prompt"} or not isinstance(row["prompt"], str) for row in records):
        raise ValueError("unexpected prompt envelope")
    if len({r["id"] for r in records}) != len(records):
        raise ValueError("duplicate prompt ID")
    # Keep even the ID outside the worker. No project imports, paths to data or
    # state from the generator in the predictor interpreter.
    worker = Path(__file__).with_name("shortcuts.py").resolve()
    with tempfile.TemporaryDirectory() as empty:
        process = subprocess.run(
            [sys.executable, "-I", "-B", "-S", worker], cwd=empty,
            input=b"".join(json_bytes(r["prompt"]) for r in records),
            stdout=subprocess.PIPE, check=True,
        )
    replies = [json.loads(line) for line in process.stdout.splitlines()]
    write_new(output, jsonl({"id": r["id"], "actions": actions}
                            for r, actions in zip(records, replies, strict=True)))


def _index(rows: list[dict]) -> dict[str, dict]:
    index = {r["id"]: r for r in rows}
    if len(index) != len(rows):
        raise ValueError("duplicate request ID")
    return index


def evaluate(directory: Path, distribution: str, seed: int) -> list[Trial]:
    """Cross-check the private files and independently reconstructed visible actions."""
    prompts = _index(_records(directory / "prompts.jsonl"))
    predictions = _index(_records(directory / "predictions.jsonl"))
    answers = _index(_records(directory / "private/answers.jsonl"))
    if prompts.keys() != answers.keys() or predictions.keys() != answers.keys():
        raise ValueError("missing or foreign request IDs")

    sites = {}
    slots = Counter()
    for row in _records(directory / "private/sites.jsonl"):
        site = Site(tuple(Run(**r) for r in row["runs"]), row["policy"])
        results = verified_reference(site)
        if row["reference"] != {rule: values._asdict() for rule, values in results.items()}:
            raise ValueError("mismatched audited totals")
        if row["site"] in sites:
            raise ValueError("duplicate site")
        sites[row["site"]] = (site, results)
        if distribution != "phase1":
            slots[stratum(results), site.policy, results[ALL].winner, row["focus"], row["tested_rule"]] += 1
    if distribution == "challenge":
        required = product(STRATA, POLICIES, LINES, DESIGN["focuses"], POLICIES)
        if slots != Counter(required):
            raise ValueError("incomplete challenge selection blocks")
    if distribution == "reference":
        required = product(STRATA, POLICIES, LINES, ["reference"], [None])
        if slots != Counter({slot: 12 for slot in required}):
            raise ValueError("incomplete reference selection blocks")

    trials = []
    cells = Counter()
    paired_actions = {}
    strategy_names = None
    for rid, row in answers.items():
        key = Answer(**row)
        site, results = sites[key.site]
        cells[key.site, (key.layout, key.supplied, key.guided)] += 1
        visible = site.policy if key.supplied else None
        text = prompts[rid]["prompt"]
        parsed = parse_prompt(text)
        if (parsed.rows != site.runs or parsed.rule != visible or parsed.layout != key.layout
                or parsed.guided != key.guided or text != render(site.runs, key.layout, visible, key.guided)):
            raise ValueError("prompt does not preserve the intended visible evidence")
        actions = predictions[rid]["actions"]
        if strategy_names is None:
            strategy_names = set(actions)
        if (len(actions) != 26 or set(actions) != strategy_names
                or any(action not in ACTIONS for action in actions.values())):
            raise ValueError("incomplete or invalid strategy output")
        # These deterministic baselines use identical measurements and rules in
        # all four representations. Never impose this restriction on model replies.
        if paired_actions.setdefault((key.site, key.supplied), actions) != actions:
            raise ValueError("strategy changed across layout or guidance")
        if (key.stratum != stratum(results) or key.expected != expected_action(results, visible)
                or key.expected != actions["ratio/agree"]):
            raise ValueError("disagreement between visible arithmetic and reference key")
        supplied_result = results[visible] if visible is not None else None
        trials.append(Trial(distribution, seed, key, text, actions, supplied_result))
    if cells != Counter(product(sites, CONDITIONS)):
        raise ValueError("incomplete or repeated site conditions")
    return trials
