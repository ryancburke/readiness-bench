"""Disjoint clarity rotations and a private coordinator copy with real input text."""

from pathlib import Path
import json

from ..artifacts import json_bytes, write_new
from ..experiment.pilot import sha
from ..phase4a1 import review as forms
from . import PROOF, ROOT, VERSION, VIEWS, require
from .generate import factories
from .panel import anchor, checked, history, views

# Two single plant notices over a dispute, two genuine deferrals, two stable
# unresolved cases and one inherited rule. No reader sees a factory twice.
CASES = (
    (101, "plant_all", "action", "core", "goal"),
    (102, "plant_normal", "action", "core", "steps"),
    (103, "group_conflict", "action", "core", "steps"),
    (104, "missing", "action", "core", "goal"),
    (105, "missing", "action", "core", "steps"),
    (106, "group_conflict", "action", "core", "goal"),
    (107, "group_all", "action", "core", "goal"),
)


def clarity(_):
    entries = []
    for site, (number, state, _, _, guide) in zip(factories(clarity=True), CASES, strict=True):
        require(site.site == number, "reader site")
        item = anchor(site, state, guide)
        h = history(site.facts, site.boundary, site.old_first)
        for view, text, digest in views(site, item, h):
            entries.append(checked(site, item, view, text, digest, "clarity", "core"))
    return entries, []


OPTIONS = dict(loader=clarity, cases=CASES, version=VERSION)


def worksheets(folder: Path):
    return forms.worksheets(None, folder, **OPTIONS)


def review(paths):
    result = forms.review(None, paths, **OPTIONS)
    result["status"] = ("pending_returns" if result["missing"] else
                        "adjudicate" if result["inspect"] else "check_independence_and_domain_review")
    return result


def inspect(rows, path: Path):
    """Use only the eight designated diagnostic factories. No volunteer cases."""
    selected = {k["site"] for _, k in rows if k["family"] == "control"}
    measured = json.loads((PROOF/"receipts.json").read_bytes())["measurements"]
    items = {}
    for i, (msg, key) in enumerate(rows):
        if key["site"] in selected:
            name = "/".join(str(key[k]) for k in ("site", "state", "guidance", "view", "variant"))
            items[name] = dict(prompt=msg["prompt"], tokens={m: rec["rows"][i][0] for m, rec in measured.items()},
                               **{k: key[k] for k in ("authority", "expected", "worlds", "inventory")})
    require(len(selected) == 8 and len(items) == 8*(6*2*len(VIEWS)+126+98+15), "review selection")
    payload = json_bytes(items).decode().replace("<", "\\u003c")
    html = (ROOT/"inspect.html").read_text(encoding="utf-8").replace("@DATA@", payload)
    write_new(path, html.encode())
    return dict(sites=sorted(selected), presentations=len(items), contains_answers=True, sha256=sha(html.encode()))
