"""Freeze a two-by-two intervention on each Phase 3F official-rate presentation."""

import json
from decimal import Decimal
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from ..phase3d.design import EXTRA, SITES, VARIANTS
from ..phase3f import panel as previous
from ..phase3f.design import KNOWN

ROOT = Path(__file__).parent
VERSION = "phase3g-v1"
SEED = 37001
MODEL = "14b"
PUBLIC, PRIVATE = "prompts.jsonl", "private/key.jsonl"
DIRECTIONS = ("higher", "lower")
CELLS = tuple(product(KNOWN, KNOWN, DIRECTIONS))  # numeric origin, displayed cue, instruction
BUDGET = len(CELLS) * (len(SITES) + len(EXTRA) * (len(VARIANTS) - 1))


def pin() -> dict:
    return json.loads((ROOT / "pins.json").read_bytes())


def source():
    """Only inputs and keys are used here. Historic replies are for a later audit."""
    files = previous.build()
    if {k: sha(v) for k, v in files.items()} != previous.pin()["panel"]:
        raise ValueError("Phase 3F panel drift")
    for p, k in zip(files[PUBLIC].splitlines(), files[PRIVATE].splitlines(), strict=True):
        prompt, key = json.loads(p), json.loads(k)
        if prompt["call"] != key["call"]:
            raise ValueError("unmatched historical key")
        if key["task"] == "single":
            yield prompt, key


def build() -> dict[str, bytes]:
    pairs = []
    for old, key in source():
        lines = old["prompt"].splitlines()
        origin = key["rule"]
        if (lines[0].count(" higher ") != 1 or lines[-2] != f"Local rule: {origin}."
                or lines[-5] != "line kWh_per_kg"):
            raise ValueError("unexpected source template")
        rates = {l: Decimal(n) for l, n in (row.split() for row in lines[-4:-2])}
        if (set(rates) != {"A", "B"} or rates["A"] == rates["B"]
                or max(rates, key=rates.get) != key["expected"]):
            raise ValueError("visible and historical reference disagree")
        for cue, direction in product(KNOWN, DIRECTIONS):
            question = lines[0].replace(" higher ", f" {direction} ")
            text = "\n".join([question, *lines[1:-2], f"Local rule: {cue}.", lines[-1]])
            digest = sha(text.encode())
            call = sha(json_bytes([VERSION, digest]))[:32]
            visible = dict(call=call, prompt=text, prompt_sha256=digest, cap=32)
            target = (max if direction == "higher" else min)(rates, key=rates.get)
            meta = {f: key[f] for f in ("site", "stratum", "variant", "first", "order")}
            private = dict(**meta, call=call, origin=origin, cue=cue, direction=direction,
                           expected=target, source_call=old["call"])
            pairs.append((visible, private))
    Random(f"{SEED}/order").shuffle(pairs)
    if len(pairs) != BUDGET or len({p["call"] for p, _ in pairs}) != BUDGET:
        raise ValueError("duplicate or incomplete schedule")
    prompts, keys = zip(*pairs, strict=True)
    return {PUBLIC: jsonl(prompts), PRIVATE: jsonl(keys)}


def verify_panel(root: Path, *, create=False) -> dict:
    files = build()
    hashes = {k: sha(v) for k, v in files.items()}
    if hashes != pin()["panel"]:
        raise ValueError("panel or key differs from the frozen design")
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root / "private").mkdir(mode=0o700)
        for k, content in files.items():
            write_new(root / k, content)
    if any((root / k).read_bytes() != content for k, content in files.items()):
        raise ValueError("unexpected public panel or private key")
    return dict(version=VERSION, sites=len(SITES), base=len(CELLS)*len(SITES),
                scheduled=BUDGET, fingerprints=hashes)


def public(root: Path) -> list[dict]:
    data = (root / PUBLIC).read_bytes()
    if sha(data) != pin()["panel"][PUBLIC]:
        raise ValueError("different public schedule")
    return list(map(json.loads, data.splitlines()))
