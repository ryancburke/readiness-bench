"""Fixed Phase 4C.1a development supplement. No worker, network or generation path."""

import json
from pathlib import Path

from ..phase4c1 import PLAN as BASE, MODELS, REPO, TASKS, VIEWS, WORDS, frozen, require, sha

ROOT = Path(__file__).parent
PROOF = REPO / "docs/phase4c1a-evidence"
LOCK = REPO / "docs/phase4c1a-lock.md"
PLAN = json.loads((ROOT / "design.json").read_bytes())
LOCK_COMMIT = "a16f78d07a9123b7fa208d256734fb5adee68f02"


def check_lock():
    frozen()
    require(sha((ROOT / "design.json").read_bytes()) ==
            "63ed4a6254fa0a9d61253cce4074b99510391fc87e9cdfe047f30ee9f9b05b17", "scope changed")
    require(sha(LOCK.read_bytes()) ==
            "50084cd73e8c30d066ba3acd0441d1fceca933229e19ef6b6bd799e6436b1066", "rule changed")
    require(PLAN == json.loads((ROOT / "design.json").read_bytes()) and list(MODELS) == PLAN["models"]
            and not PLAN["gate"]["inference_authorized"] and PLAN["generation_budget"] == 0,
            "offline design changed")
    for path, digest in PLAN["pins"].items():
        require(sha((REPO / path).read_bytes()) == digest, "pinned source changed " + path)


def rank(*parts):
    return sha("/".join(map(str, (PLAN["version"], PLAN["seed"], *parts))).encode())
