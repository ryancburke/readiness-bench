"""Build the paired schedule and physically separate its public and evaluator files."""

import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..calibration.panel import schedule as calibration
from ..experiment.pilot import sha
from ..label_swap.panel import schedule as swaps
from .sites import EXTRA, FLIP, ORDERS, SEED, cases, evidence_order, reverse_lines, verify
from .views import SCHEMAS, decode, directive, render

VERSION = "phase3b-v1"
VARIANTS = ("base", "entity", "options", "evidence")
BLOCKS = {"interface": 72, "4b": 288, "14b": 288}
PIN = Path(__file__).with_name("panel.sha256")


def interface() -> list[dict]:
    return [dict(call=r["call"], prompt=r["prompt"], prompt_sha256=r["prompt_sha256"],
                 cap=r.get("cap", 32)) for r in calibration() + swaps()]


def build() -> dict[str, bytes]:
    pairs = []
    sites = cases()
    for site in sites:
        base = verify(site.main)
        for view in SCHEMAS:
            variants = ["base", "steps"]
            if view in ("R0", "R2"):
                variants += ["hidden"]
                if site.slot in EXTRA:
                    variants += list(VARIANTS[1:])
            for variant in variants:
                data, order = site.main, site.order
                if variant == "hidden":
                    data, order = site.hidden, site.hidden_order
                elif variant == "entity":
                    data = reverse_lines(data)
                elif variant == "evidence":
                    data = evidence_order(data)
                elif variant == "options":
                    order = order.translate(str.maketrans("AB", "BA"))
                text = render(data, view, variant == "steps", order)
                decoded = decode(text)
                if decoded != data or not text.endswith(directive(order)):
                    raise ValueError("unfaithful representation")
                answer = verify(decoded)
                if variant != "hidden" and answer != (FLIP[base] if variant == "entity" else base):
                    raise ValueError("unexpected counterfactual change")
                digest = sha(text.encode())
                ident = sha(json_bytes([VERSION, digest]))[:32]
                prompt = dict(call=ident, prompt=text, prompt_sha256=digest, cap=32)
                key = dict(call=ident, site=site.slot, stratum=site.stratum, band=site.band,
                           view=view, variant=variant, order=order, first=data.assignments[0][2],
                           expected=answer)
                pairs.append((prompt, key))
    Random(f"{SEED}/order").shuffle(pairs)
    prompts, keys = zip(*pairs, strict=True)
    if len(prompts) != 288 or len({p["call"] for p in prompts}) != 288:
        raise ValueError("duplicate or incomplete schedule")
    base = [r for r in keys if r["view"] == "R0" and r["variant"] == "base"]
    slots = {(r["order"], r["expected"], r["first"]) for r in base}
    if slots != {(o, a, b) for o in ORDERS for a in "AB" for b in "AB"}:
        raise ValueError("counterbalance broken")
    return {"panel.jsonl": jsonl(prompts), "interface.jsonl": jsonl(interface()),
            "private/key.jsonl": jsonl(keys), "private/sites.jsonl": jsonl(map(asdict, sites))}


def fingerprints(files: dict) -> dict:
    return {name: sha(data) for name, data in files.items()}


def pins() -> dict:
    return json.loads(PIN.read_bytes())


def create(root: Path) -> dict:
    files = build()
    if fingerprints(files) != pins():
        raise ValueError("panel differs from frozen design")
    root.mkdir(exist_ok=False, parents=True)
    (root / "private").mkdir(mode=0o700)
    for name, data in files.items():
        write_new(root / name, data)
    return verify_panel(root)


def verify_panel(root: Path) -> dict:
    files = build()
    if fingerprints(files) != pins() or any((root / k).read_bytes() != v for k, v in files.items()):
        raise ValueError("panel or reference drift")
    keys = list(map(json.loads, files["private/key.jsonl"].splitlines()))
    return dict(version=VERSION, sites=len({k["site"] for k in keys}),
                decisions_per_model=len(keys), counts=dict(Counter(k["variant"] for k in keys)),
                fingerprints=pins(), max_new_calls=sum(BLOCKS.values()))


def public(root: Path, block: str) -> list[dict]:
    name = "interface.jsonl" if block == "interface" else "panel.jsonl"
    data = (root / name).read_bytes()
    if sha(data) != pins()[name]:
        raise ValueError("different public schedule")
    rows = list(map(json.loads, data.splitlines()))
    if (len(rows) != BLOCKS[block] or len({r["call"] for r in rows}) != len(rows)
            or any(sha(r["prompt"].encode()) != r["prompt_sha256"] for r in rows)):
        raise ValueError("ineligible request")
    return rows
