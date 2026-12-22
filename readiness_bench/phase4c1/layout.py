"""One disclosed pre-inference amendment to allocation presentation. No new sampling."""

from collections import Counter

from ..artifacts import json_bytes
from . import PLAN, PROOF, ROOT, REPO, TASKS, rank, require, sha
from .sample import draw, frame, layout

PINS = {
    ROOT / "design.json": "6de30be500176f0942667803c9d594b2c579fa98a14a9c8f53d075e908353237",
    ROOT / "sample.py": "a3df0c62a09378d473cb272f8ab97abaf6b176863ed46fb58786ce7a9216f18e",
    ROOT / "__init__.py": "682dd65040393f46ee654f793b247dd9cda36ecc0b0984a6984962374a6fa0e0",
    REPO / "docs/phase4c1-lock.md": "3f3715f5aaf6893a00f7953519846996aa3e60d79ad78d9f45fd0b778edeb8d7",
    PROOF / "draw.json": "7e7da7a055697b1cea0d6c31fcaa53d2df6a69d0e3f969fd773118dc7cf1e63f",
}


def presentations():
    for path, digest in PINS.items():
        require(sha(path.read_bytes()) == digest, "sampling lock changed " + path.name)
    require(json_bytes(draw(), pretty=True) == (PROOF / "draw.json").read_bytes(), "changed sample")
    result = {t: layout(t) for t in TASKS}
    rows = result["allocation"]
    meta = frame()
    for b, block in enumerate(PLAN["blocks"]["allocation"]):
        for label in "AB":
            ids = [i for i in rows if meta["allocation", i]["block"] == block
                   and meta["allocation", i]["high"] == label]
            require(len(ids) == 3, "high-site balance changed")
            n = 2 if label == "AB"[b] else 1
            for j, i in enumerate(sorted(ids, key=lambda s: rank("row", "allocation", s))):
                rows[i]["reverse"] = j < n
    count = Counter((meta["allocation", i]["high"], x["reverse"]) for i, x in rows.items())
    require(len(count) == 4 and set(count.values()) == {3}, "allocation row imbalance")
    return result
