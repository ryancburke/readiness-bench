"""Fresh rate tables, retaining the Phase 4B.1 layout, direction and decision rule."""

import json
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.views import directive
from ..experiment.pilot import sha
from ..phase3f.panel import UNCERTAIN
from ..phase4b.panel import DIRECTIONS, MIN_COMPLETE, PRIVATE, PUBLIC, TIME_LIMIT_S
from ..phase4b1.panel import FRAMES

ROOT = Path(__file__).parent
VERSION = "phase4c0-v1"
MODELS = ("4b", "9b")
MODES = ("plain", "generic")
SEED = 43001
# Thousandths, fixed option order. Each i and i+4 match except for the two rates.
TABLES = (
    (589, 582, "ABI"), (738, 423, "BIA"), (720, 713, "IBA"), (830, 515, "AIB"),
    (470, 477, "ABI"), (493, 808, "BIA"), (787, 794, "IBA"), (316, 631, "AIB"),
)
CELLS = tuple(product(MODES, DIRECTIONS, "AB"))
BUDGET = len(TABLES) * len(CELLS)
TOKENS = {"4b": 96, "9b": 103}


def pin() -> dict:
    return json.loads((ROOT / "pins.json").read_bytes())


def build() -> dict[str, bytes]:
    pairs = []
    for i, (a, b, order) in enumerate(TABLES, 1):
        for mode, direction, first in CELLS:
            question, inclusion, header = FRAMES[mode]
            lines = [question.replace(" higher ", f" {direction} "), UNCERTAIN, inclusion, header]
            rows = [f"A 0.{a:03d}", f"B 0.{b:03d}"]
            lines.extend(rows if first == "A" else rows[::-1])
            text = "\n".join([*lines, directive(order)])
            digest = sha(text.encode())
            call = sha(json_bytes([VERSION, digest]))[:32]
            target = "A" if (a > b) == (direction == "higher") else "B"
            visible = dict(call=call, prompt=text, prompt_sha256=digest, cap=32)
            private = dict(call=call, table=i, mode=mode, direction=direction, first=first,
                           gap=abs(a-b), order=order, expected=target)
            pairs.append((visible, private))
    Random(f"{SEED}/order").shuffle(pairs)
    if len(pairs) != 64 or len({p["call"] for p, _ in pairs}) != BUDGET:
        raise ValueError("duplicate or incomplete calibration")
    prompts, keys = zip(*pairs, strict=True)
    return {PUBLIC: jsonl(prompts), PRIVATE: jsonl(keys)}


def verify_panel(root: Path, *, create=False) -> dict:
    files = build()
    hashes = {k: sha(v) for k, v in files.items()}
    plan = pin()
    if (hashes != plan["panel"] or plan["version"] != VERSION or
            plan["required"] != MIN_COMPLETE or plan["tokens"] != TOKENS):
        raise ValueError("panel or decision rule changed")
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root / "private").mkdir(mode=0o700)
        for k, content in files.items():
            write_new(root / k, content)
    if any((root / k).read_bytes() != content for k, content in files.items()):
        raise ValueError("unexpected public panel or private key")
    return dict(version=VERSION, tables=len(TABLES), per_model=BUDGET, required=MIN_COMPLETE,
                total=BUDGET * len(MODELS), fingerprints=hashes)


def public(root: Path) -> list[dict]:
    data = (root / PUBLIC).read_bytes()
    if sha(data) != pin()["panel"][PUBLIC]:
        raise ValueError("different public schedule")
    return list(map(json.loads, data.splitlines()))
