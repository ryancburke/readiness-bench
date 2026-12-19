"""Only the Phase 2C public inputs are needed to plan a Phase 3A run."""

import json
from pathlib import Path

from ..artifacts import json_bytes
from ..experiment.pilot import public_schedule, sha

PLAN_FILE = Path(__file__).with_name("phase3a-v1.json")
PLAN_SHA = "c25f36e296e973d0d773e45bc72591e0f2c909760fcbcce4e495ef3f13ed3d74"


def design() -> dict:
    raw = PLAN_FILE.read_bytes()
    if sha(raw) != PLAN_SHA:
        raise ValueError("Phase 3A design drift")
    return json.loads(raw)


def schedule(pilot: Path) -> list[dict]:
    spec = design()
    if sha((pilot / "manifest.json").read_bytes()) != spec["pilot_sha256"]:
        raise ValueError("pilot mismatch")
    rows = public_schedule(pilot, spec["panel"])
    metadata = [{k: v for k, v in row.items() if k != "prompt"} for row in rows]
    if (len(rows) != spec["budget"] or sha(json_bytes(metadata)) != spec["schedule_sha256"]
            or len({r["id"] for r in rows}) != len(rows)):
        raise ValueError("ineligible or changed schedule")
    for row in rows:
        if (row["contract"] != spec["contract"] or sha(row["prompt"].encode()) != row["prompt_sha256"]
                or "-supplied-" not in row["condition"]):
            raise ValueError("invalid input or incorrect response contract")
    return [{**row, "trial": 1, "call": row["id"] + ".1"} for row in rows]


def dry_run(pilot: Path) -> dict:
    rows = schedule(pilot)
    return {"mode": "dry run, no model loaded", "design": design(), "scheduled": len(rows),
            "conditions": {name: sum(row["condition"] == name for row in rows)
                           for name in sorted({r["condition"] for r in rows})},
            "max_prompt_bytes": max(len(r["prompt"].encode()) for r in rows)}
