"""Phase 4C.2. Frozen local design and synthetic rehearsal only."""

import json
from pathlib import Path

from ..phase4c1 import REPO, VIEWS, WORDS, require, sha

ROOT = Path(__file__).parent
PROOF = REPO / "docs/phase4c2-evidence"
LOCK = REPO / "docs/phase4c2-lock.md"
COMMIT = "0c9c60f02b0bbe4c7fd9ad8e62b40fe248003a8a"
PLAN = json.loads((ROOT / "design.json").read_bytes())
MODELS = tuple(PLAN["block_order"])
LIMITS = PLAN["limits"]
TOTAL = 8256
N = 2064


def check_lock():
    raw = (ROOT / "design.json").read_bytes()
    require(sha(raw) == "887da1751435cd11207707dabe7e395ddd429068bf0cdce44cd9fe5d0215b5ce"
            and PLAN == json.loads(raw) and tuple(PLAN["block_order"]) == MODELS
            and LIMITS == PLAN["limits"] and N*len(MODELS) == TOTAL == PLAN["total"], "design drift")
    require(sha(LOCK.read_bytes()) == "3a4de69db2ff0ac80161740657cf704136db7bd391329dfb52db15f9cfd53f7c"
            and sha((ROOT / "ids.txt").read_bytes()) == PLAN["ids_sha256"], "lock or sequence drift")
    for path, digest in PLAN["pins"].items():
        require(sha((REPO/path).read_bytes()) == digest, "changed upstream file " + path)
