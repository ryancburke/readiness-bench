"""Offline experimental design. No model adapters, secrets or confirmation data."""

import json
from pathlib import Path
from random import Random

from ..phase4a1.diagnostics import require

ROOT = Path(__file__).parent
PROOF = ROOT.parents[1] / "docs" / "phase4a2-evidence"
PLAN = json.loads((ROOT / "design.json").read_bytes())
VERSION = PLAN["version"]
BLOCKS = tuple(PLAN["blocks"])
VIEWS = tuple(PLAN["views"])
SUPPLIED = tuple(PLAN["supplied"])
UNRESOLVED = tuple(PLAN["unresolved"])
STATES = SUPPLIED + UNRESOLVED
GUIDES = tuple(PLAN["guidance"])
require(PLAN["generation_budget"] == 0 and not PLAN["confirmation_generated"]
        and PLAN["split"] == "exposed-development", "review design only")


def stream(*parts: object) -> Random:
    return Random("/".join(map(str, (VERSION, PLAN["seed"], *parts))))
