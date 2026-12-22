"""Exposed Phase 4A.4 development instrument. No inference path."""

import json
from pathlib import Path
from random import Random

from ..phase4a3 import GUIDES, PLAN as PREVIOUS, RISK, VIEWS, require, sha

ROOT = Path(__file__).parent
REPO = ROOT.parents[1]
PROOF = REPO / "docs" / "phase4a4-evidence"
PLAN = json.loads((ROOT / "design.json").read_bytes())
VERSION = PLAN["version"]
TASKS = tuple(PLAN["blocks"])
UNITS = range(1, 49)


def stream(*items) -> Random:
    return Random("/".join(map(str, (VERSION, PLAN["seed"], *items))))


def frozen():
    pins = {
        "readiness_bench/phase4a4/design.json": "17f1c4b791d1421996f024860e7dc261506a0f0b48349031293ebc23159ae859",
        "docs/phase4a4-stop.md": "38fd7cfa2a988c1ec5d35e522bfb9406f220e1e33f88c9565f8e5bee36e10439",
        **PLAN["pinned_sha256"],
    }
    for name, digest in pins.items():
        require(sha((REPO / name).read_bytes()) == digest, "frozen input changed " + name)
    require(not PLAN["generation_budget"] and not PLAN["confirmation_generated"]
            and PLAN["split"] == "exposed-development" and PLAN["stop"] == "hold_for_review_before_phase4b",
            "offline development only")
    for field in ("views", "guidance", "risk_views", "context", "reserve"):
        require(PLAN[field] == PREVIOUS[field], "incompatible schedule")
    for task in TASKS:
        require(PLAN[task] == PREVIOUS[task+"_states"] and PLAN["blocks"][task] == PREVIOUS[task+"_blocks"],
                "incompatible core")
    for role in ("candidate", "reference"):
        require(PLAN["analysis"][role] == PREVIOUS[role], "unpriced replacement")
    return pins
