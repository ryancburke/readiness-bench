"""Version-specific grammar and design. Earlier readers keep the two-meter contract."""

import json
from pathlib import Path
from random import Random

from ..phase4a.domain import Evidence
from ..phase4a1.text import decode as read_case

ROOT = Path(__file__).parent
PROOF = ROOT.parents[1] / "docs" / "phase4a1b-evidence"
PLAN = json.loads((ROOT / "design.json").read_bytes())
VERSION = PLAN["version"]
VIEWS = tuple(PLAN["views"])
BLOCKS = tuple(PLAN["generators"])
STOP = PLAN["stop"]


class History(Evidence):
    meter_sets = tuple(tuple(f"M{i+1}" for i in range(n)) for n in PLAN["meter_counts"])
    report_days = (*PLAN["reports"], max(PLAN["reports"])+1)
    window_counts = (1, 2, 3)

    @property
    def meters(self):
        return tuple(sorted({r.meter for r in self.runs}))


def decode(text):
    return read_case(text, evidence_type=History)


def stream(block, *parts):
    return Random("/".join(map(str, (VERSION, PLAN["generators"][block], *parts))))


def block_for(number):
    return BLOCKS[(number-1)//STOP["factories_per_generator"]]
