"""Replay pinned offline tokenizer measurements, including all matched contrasts."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import median

from ..experiment.pilot import sha
from .generate import PLAN, ROOT
from .panel import PUBLIC, VIEWS, load_panel

EVIDENCE = ROOT.parents[1] / "docs" / "phase4a-evidence" / "v2"
PIN = "85b4f04a4a46b9e2a971fb0c25ebc49e9ed9b803f133d8fe3b67154321c6ea50"


def span(values):
    return dict(min=min(values), median=median(values), max=max(values))


def report(root: Path, receipt: Path = EVIDENCE / "receipts.json") -> dict:
    panel = load_panel(root)
    raw = receipt.read_bytes()
    if sha(raw) != PIN:
        raise ValueError("unrecognised tokenization receipts")
    stored = json.loads(raw)
    if stored["public_sha256"] != sha((root / PUBLIC).read_bytes()):
        raise ValueError("input drift")
    limit = PLAN["context"] - PLAN["reserve"]
    results = {}
    for model, records in stored["measurements"].items():
        by_view, paired, lengths = defaultdict(list), defaultdict(list), {}
        for (_, k), values in zip(panel, records["rows"], strict=True):
            n, start, first, last = values
            if not (0 < start < first < last < n <= limit):
                raise ValueError("truncation risk or invalid evidence offsets")
            idx = tuple(k[f] for f in ("site", "state", "guidance", "variant", "view"))
            lengths[idx] = n
            if k["variant"] == "base":
                by_view[k["view"]].append(values)
        for (i, state, guidance, variant, view), n in lengths.items():
            reference = lengths[i, state, "goal", "base", view]
            if variant != "base":
                paired[variant].append(n - reference)
            elif guidance == "steps":
                paired["guidance"].append(n - reference)
            if variant == "base" and state != "ALL":
                paired[state+"-ALL"].append(n - lengths[i, "ALL", guidance, variant, view])
            if variant == "base" and view != VIEWS[0]:
                previous = VIEWS[VIEWS.index(view)-1]
                paired[view+"-"+previous].append(n - lengths[i, state, guidance, variant, previous])
        fields = ("input_tokens", "first_run", "first_notice", "last_notice")
        views = {name: {f: span(col) for f, col in zip(fields, zip(*by_view[name]), strict=True)} for name in VIEWS}
        deltas = {key: dict(n=len(vals), equal=vals.count(0), **span(vals)) for key, vals in paired.items()}
        for name in ("guidance", *PLAN["alternates"]):
            if deltas[name]["equal"] != deltas[name]["n"]:
                raise ValueError(f"{name} changes context length")
        results[model] = dict(count=len(lengths), total_tokens=sum(lengths.values()), max_input=max(lengths.values()),
                              margin=limit-max(lengths.values()), base=views, differences=deltas)
    return dict(context=PLAN["context"], reserve=PLAN["reserve"], tokenizer_version=stored["version"],
                zero_based_token_positions=True, models=results)
