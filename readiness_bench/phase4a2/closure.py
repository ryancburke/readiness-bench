"""Reproduce the exposed parent-priority counterexample against the frozen predecessor."""

import hashlib
import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

from ..experiment.pilot import sha
from ..phase4a.domain import ABSTAIN, RULES
from ..phase4a1.reference import check, solve
from ..phase4a1.text import prompt
from ..phase4a.render import Display
from ..phase4a1c.config import PROOF as PREVIOUS, block_for, decode
from . import PLAN, require


def closure() -> dict:
    pinned = PLAN["predecessor"]
    for name in ("manifest", "stop"):
        require(sha((PREVIOUS / f"{name}.json").read_bytes()) == pinned[name], "predecessor drift")
    stop = json.loads((PREVIOUS / "stop.json").read_bytes())
    require(stop["decision"] == "stop_for_review" and stop["model_calls"] == 0
            and stop["evidence_sha256"]["manifest"] == pinned["manifest"], "invalid stopping record")
    return dict(pinned, disposition="closed_development_only", prompts=stop["prompts"],
                pairs=stop["pairs"], human_clarity="pending", inference_authorized=False)


def regression(root: Path) -> dict:
    """Read the released 4A.1c files, change one end at a time in memory only."""
    freeze = closure()
    manifest = (root / "manifest.json").read_bytes()
    require(sha(manifest) == freeze["manifest"], "wrong prior panel")

    def read(name):
        with (root / name).open("rb") as source:
            require(hashlib.file_digest(source, "sha256").hexdigest() == json.loads(manifest)["sha256"][name],
                    "prior panel drift")
            source.seek(0)
            yield from map(json.loads, source)

    physical = list(read("private/physical.jsonl"))
    require(len(physical) == 96 and all(len({r["day"] for r in site["events"]}) == 8
                                       for site in physical), "unexpected prior event dates")

    report, seen = {}, set()
    for message, key in zip(read("prompts.jsonl"), read("private/key.jsonl"), strict=True):
        require(key["id"] == message["id"], "prior pairing")
        case = decode(message["prompt"])
        f = case.parsed.facts
        current = [n for n in f.notices if n.start <= f.report < n.end]
        local, parent = ({n.rule for n in current if n.scope == s} for s in ("P1", f.parent))
        require(not (len(local) == 1 and len(parent) == 2), "old precedence assumption no longer holds")
        bucket = report.setdefault(block_for(key["site"]), Counter())
        bucket["checked"] += 1
        if (key["view"], key["guidance"], key["task"], key["variant"]) != ("L4", "goal", "action", "opp_now"):
            continue
        require(not local and len(parent) == 2 and key["site"] not in seen, "wrong conflict")
        seen.add(key["site"])
        edits = [n for n in f.notices if n.scope == "P1" and n.end == f.report]
        require(len(edits) == 2 and {n.rule for n in edits} == set(RULES), "missing plant edits")
        for n in edits:
            revised = replace(f, notices=tuple(x._replace(end=f.report+1) if x == n else x for x in f.notices))
            style = Display(case.parsed.order, names=case.parsed.names,
                            energy_first="status energy_kWh output_kg" in message["prompt"])
            text = prompt(revised, "L4", style, case.reversed_rules)
            require(sum(x != y for x, y in zip(message["prompt"].split(), text.split(), strict=True)) == 1,
                    "expected one edit")
            parsed = decode(text)
            require(check(parsed.parsed.facts).authority == "PLANT_"+n.rule
                    and solve(parsed) in ("A", "B"), "bad priority")
            bucket["wrong_authorities_if_parent_conflict_first"] += 1
            bucket["needless_deferrals"] += key["expected"] == ABSTAIN
    require(len(seen) == 96 and sum(c["checked"] for c in report.values()) == freeze["prompts"]
            and all(c["wrong_authorities_if_parent_conflict_first"] == 96
                    and c["needless_deferrals"] == 48 for c in report.values()), "lost prior witness")
    return dict(closure=freeze, prior_distinct_days=8, synthetic_edits=report)
