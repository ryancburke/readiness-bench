"""Phase 4C.1. Offline design only, with no inference entry point."""

import json
from hashlib import sha256
from pathlib import Path

from ..phase4a3 import require

ROOT = Path(__file__).parent
REPO = ROOT.parents[1]
PROOF = REPO / "docs/phase4c1-evidence"
PLAN = json.loads((ROOT / "design.json").read_bytes())
MODELS = tuple(PLAN["models"])
TASKS = tuple(PLAN["blocks"])
VIEWS = PLAN["views"]
WORDS = PLAN["wordings"]


def sha(data: bytes) -> str:
    return sha256(data).hexdigest()


def rank(*items) -> str:
    return sha("/".join((PLAN["parent"], PLAN["version"], PLAN["seed"], *map(str, items))).encode())


def frozen():
    require(PLAN["gate"]["generation_budget"] == 0 and not PLAN["gate"]["inference_authorized"]
            and PLAN["gate"]["previous_pair"] == "failed_hold", "offline hold changed")
    for p, h in PLAN["pinned"].items():
        require(sha((REPO / p).read_bytes()) == h, "historical drift " + p)
    for name, spec in PLAN["models"].items():
        data = (REPO / spec["source"]).read_bytes()
        worker = json.loads(data)["worker"]
        require(sha(data) == spec["sha256"] and all(worker[k] == spec[k] for k in ("model","revision","precision"))
                and worker["runtime"]["mlx-lm"] == spec["mlx_lm"], "snapshot changed " + name)
