"""Assemble a local side-by-side inspection copy. This copy contains the private key."""

import json
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..experiment.pilot import sha
from .budget import EVIDENCE, PIN
from .generate import ROOT
from .panel import VIEWS, load_panel

EXAMPLES = (20, 11, 26, 16)  # two policy paths in each outcome stratum


def assemble(root: Path, output: Path) -> dict:
    panel = load_panel(root)
    raw = (EVIDENCE / "receipts.json").read_bytes()
    if sha(raw) != PIN:
        raise ValueError("unverified receipts")
    measurements = json.loads(raw)["measurements"]
    items = {}
    for i, (msg, key) in enumerate(panel):
        if key["site"] not in EXAMPLES or key["variant"] != "base":
            continue
        name = f'{key["site"]}/{key["state"]}/{key["guidance"]}'
        item = items.setdefault(name, dict(expected=key["expected"], inventory=key["inventory"],
                                           worlds=key["worlds"], views={}))
        if any(key[f] != item[f] for f in ("expected", "worlds", "inventory")):
            raise ValueError("view mismatch")
        item["views"][key["view"]] = dict(prompt=msg["prompt"],
                                         tokens={m: data["rows"][i][0] for m, data in measurements.items()})
    if len(items) != 32 or any(set(item["views"]) != set(VIEWS) for item in items.values()):
        raise ValueError("incomplete sample")
    payload = json_bytes(items).decode().replace("<", "\\u003c")
    html = (ROOT / "inspect.html").read_text(encoding="utf-8").replace("@DATA@", payload)
    write_new(output, html.encode())
    return dict(factories=len(EXAMPLES), presentations=len(items)*len(VIEWS), contains_answers=True,
                sha256=sha(html.encode()))
