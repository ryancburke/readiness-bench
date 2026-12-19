"""Two exposed development tasks. No inference, holdout generation or remote access."""

import hashlib
import json
from pathlib import Path
from random import Random

ROOT = Path(__file__).parent
PROOF = ROOT.parents[1] / "docs" / "phase4a3-evidence"
PLAN = json.loads((ROOT / "design.json").read_bytes())
VERSION = PLAN["version"]
VIEWS = tuple(PLAN["views"])
GUIDES = tuple(PLAN["guidance"])
SUPPLIED = tuple(PLAN["anchor_states"][:4])
RISK = tuple(PLAN["risk_views"])


def require(ok, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stream(*items) -> Random:
    return Random("/".join(map(str, (VERSION, PLAN["seed"], *items))))


require(PLAN["generation_budget"] == 0 and not PLAN["confirmation_generated"]
        and PLAN["split"] == "exposed-development", "development only")
