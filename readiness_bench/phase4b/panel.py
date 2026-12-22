"""Fixed development rates in thousandths. No model or prior response is needed."""

import json
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.views import directive
from ..experiment.pilot import sha
from ..phase3d.panel import QUESTION
from ..phase3f.panel import POLICIES, UNCERTAIN

ROOT = Path(__file__).parent
VERSION = "phase4b-v1"
PUBLIC, PRIVATE = "prompts.jsonl", "private/key.jsonl"
PRIMARY = ("4b", "14b")
MODELS = (*PRIMARY, "gemma")
MODES = ("plain", "named", "alias")
DIRECTIONS = ("higher", "lower")
CELLS = tuple(product(MODES, DIRECTIONS, "AB"))
# A and B in thousandths, eligibility rule, order of answer options (I = INSUFFICIENT).
TABLES = (
    (413, 406, "ALL", "ABI"), (826, 511, "ALL", "BIA"),
    (777, 770, "NORMAL", "IBA"), (644, 329, "NORMAL", "AIB"),
    (539, 546, "ALL", "ABI"), (357, 672, "ALL", "BIA"),
    (861, 868, "NORMAL", "IBA"), (588, 903, "NORMAL", "AIB"),
)
SEED = 42001
BUDGET = len(TABLES) * len(CELLS)
TIME_LIMIT_S = 2700
MIN_COMPLETE = 7


def pin() -> dict:
    return json.loads((ROOT / "pins.json").read_bytes())


def build() -> dict[str, bytes]:
    pairs = []
    for table, (a, b, rule, order) in enumerate(TABLES, 1):
        gap = abs(a - b)
        names = dict(zip(("ALL", "NORMAL"), "XY" if gap == 7 else "YX", strict=True))
        rates = {"A": a, "B": b}
        for mode, direction, first in CELLS:
            lines = [QUESTION.replace(" higher ", f" {direction} ")]
            if mode != "plain":
                lines.append(POLICIES if mode == "named" else
                             POLICIES.replace("ALL", names["ALL"]).replace("NORMAL", names["NORMAL"]))
            lines += [UNCERTAIN, ("Only eligible runs are included for both lines." if mode == "plain"
                                  else "Only eligible runs are included for the local rule."),
                      "line kWh_per_kg"]
            lines.extend(f"{l} 0.{rates[l]:03d}" for l in ("AB" if first == "A" else "BA"))
            if mode != "plain":
                cue = rule if mode == "named" else names[rule]
                lines.append(f"Local rule: {cue}.")
            text = "\n".join([*lines, directive(order)])
            digest = sha(text.encode())
            call = sha(json_bytes([VERSION, digest]))[:32]
            target = "A" if (a > b) == (direction == "higher") else "B"
            visible = dict(call=call, prompt=text, prompt_sha256=digest, cap=32)
            key = dict(call=call, table=table, mode=mode, direction=direction, first=first,
                       rule=rule, alias=names[rule], gap=gap, order=order, expected=target)
            pairs.append((visible, key))
    Random(f"{SEED}/order").shuffle(pairs)
    if len(pairs) != 96 or len({p["call"] for p, _ in pairs}) != BUDGET:
        raise ValueError("duplicate or incomplete calibration")
    prompts, keys = zip(*pairs, strict=True)
    return {PUBLIC: jsonl(prompts), PRIVATE: jsonl(keys)}


def verify_panel(root: Path, *, create=False) -> dict:
    files = build()
    hashes = {k: sha(v) for k, v in files.items()}
    if hashes != pin()["panel"] or pin()["version"] != VERSION:
        raise ValueError("panel or key differs from the frozen design")
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root / "private").mkdir(mode=0o700)
        for k, content in files.items():
            write_new(root / k, content)
    if any((root / k).read_bytes() != content for k, content in files.items()):
        raise ValueError("unexpected public panel or private key")
    return dict(version=VERSION, tables=len(TABLES), per_model=BUDGET,
                total=BUDGET * len(MODELS), fingerprints=hashes)


def public(root: Path) -> list[dict]:
    data = (root / PUBLIC).read_bytes()
    if sha(data) != pin()["panel"][PUBLIC]:
        raise ValueError("different public schedule")
    return list(map(json.loads, data.splitlines()))
