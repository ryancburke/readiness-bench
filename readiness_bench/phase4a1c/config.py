"""The revised panel uses exactly the 4A.1b evidence grammar and frozen physical sites."""

import json
from pathlib import Path

from ..phase4a1b.config import BLOCKS, PLAN as PREVIOUS, VIEWS, block_for, decode

ROOT = Path(__file__).parent
PLAN = json.loads((ROOT / "design.json").read_bytes())
PROOF = ROOT.parents[1] / "docs" / "phase4a1c-evidence"
VERSION = PLAN["version"]
STOP = PLAN["stop"]
for key, value in PREVIOUS.items():
    if key not in ("version", "predecessor", "stop") and PLAN[key] != value:
        raise ValueError(f"unpaired design field {key}")
if PLAN["predecessor"] != PREVIOUS["version"]:
    raise ValueError("unexpected predecessor")
