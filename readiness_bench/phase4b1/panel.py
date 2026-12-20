"""Fresh rate tables, retaining the Phase 4B layout, direction and decision rule."""

import json
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.views import directive
from ..experiment.pilot import sha
from ..phase3d.panel import QUESTION
from ..phase3f.panel import UNCERTAIN
from ..phase4b.panel import DIRECTIONS, MIN_COMPLETE, PRIMARY, PRIVATE, PUBLIC, TIME_LIMIT_S

ROOT = Path(__file__).parent
VERSION = "phase4b1-v1"
MODELS = PRIMARY
MODES = ("plain", "generic")
SEED = 42101
# Thousandths, fixed option order. Each i and i+4 match except for the two rates.
TABLES = (
    (428, 421, "ABI"), (827, 512, "BIA"), (724, 717, "IBA"), (681, 366, "AIB"),
    (762, 769, "ABI"), (343, 658, "BIA"), (418, 425, "IBA"), (576, 891, "AIB"),
)
CELLS = tuple(product(MODES, DIRECTIONS, "AB"))
BUDGET = len(TABLES) * len(CELLS)
TOKENS = {"4b": 96, "14b": 100}
FRAMES = {
    "plain": (QUESTION, "Only eligible runs are included for both lines.", "line kWh_per_kg"),
    "generic": ("Which listed item has the higher displayed numerical value "
                "(the measurement reported for the corresponding item below)?",
                "Only final values are shown for both items.", "item value_as_shown"),
}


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
