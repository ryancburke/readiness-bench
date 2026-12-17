"""Small, answer-free human review worksheet on disjoint development sites."""

import json
from pathlib import Path
from random import Random

from ..reference import ABSTAIN
from .pilot import public_schedule, verify
from .sampling import DESIGN


def packet(pilot: Path) -> bytes:
    verify(pilot)
    inputs = {r["id"]: r["prompt"] for r in public_schedule(pilot, "full")}
    keys = list(map(json.loads, (pilot / "private/answers.jsonl").read_bytes().splitlines()))
    sites = {s["number"]: s for s in map(json.loads, (pilot / "private/sites.jsonl").read_bytes().splitlines())}
    rng = Random(f"{DESIGN['seed']}/human-review")
    rng.shuffle(keys)
    selected, used = [], set()

    def take(name: str, unresolved: bool | None = None, policy: str | None = None) -> None:
        for key in keys:
            number = key["site"]
            if key["condition"] != name or number in used:
                continue
            if policy and sites[number]["site"]["policy"] != policy:
                continue
            if unresolved is not None and (key["expected"] == ABSTAIN) != unresolved:
                continue
            selected.append(key["id"])
            used.add(number)
            return
        raise ValueError(f"review coverage unavailable for {name}")

    take("no-status", True, "exclude")
    take("no-status", False, "exclude")
    take("no-status", False, "all")
    for name in ("units", "coded-hidden-goal", "conflict"):
        take(name, False)
        take(name, True)
    for name in ("opaque", "no-numbers", "wh", "coded-supplied-steps", "descriptive-supplied-goal",
                 "field-keyed", "field-missing", "status-keyed", "status-missing"):
        take(name)
    rng.shuffle(selected)
    lines = ["# Independent evidence review · Phase 2C", "",
             "Work unaided from one prompt at a time. Record an answer under its own contract.",
             "Separately note which interpretations are supported, the totals where relevant,",
             "and any unclear wording or incidental clues. Do not assume events or rules carry",
             "over between cases. Freeze your sheet before opening the evaluator files.", ""]
    for i, rid in enumerate(selected, 1):
        lines.extend([f"## {i}. `{rid}`", "", "```text", inputs[rid], "```", "",
                      "Answer ______    Evidence and review notes ____________________", ""])
    return "\n".join(lines).encode()
