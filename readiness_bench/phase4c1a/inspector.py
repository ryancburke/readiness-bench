"""Assemble a private review page from the exact records instead of recreating prompts."""

from collections import defaultdict
import json

from . import ROOT, TASKS
from .contrasts import PAIRS


def menus(task):
    result = []
    for edge in PAIRS[task]:
        arms = [dict(state=name, name=name, kind="direct", flag="00") for name in (edge.left, edge.right)]
        result.append(dict(label=edge.left+" → "+edge.right, kind="direct", note=edge.mechanism, arms=arms))
    controls = [("prepared figures", "verified", "verified")]
    if task == "allocation":
        controls += [(name, name, "direct") for name in ("covered", "expired")]
    for label, state, kind in controls:
        for i, j, note in (("00", "10", "candidate order"), ("00", "01", "option order"),
                           ("01", "11", "candidate order with reversed options"),
                           ("10", "11", "option order with reversed candidates")):
            names = {"00": "Original", "10": "Reversed candidates", "01": "Reversed options", "11": "Both reversed"}
            arms = [dict(state=state, name=names[f], kind=kind, flag=f) for f in (i, j)]
            result.append(dict(label=label+" · "+note, note=note, kind=kind, arms=arms))
    return result


def page(base, pairs):
    units = {task: {} for task in TASKS}
    probes = defaultdict(list)
    for m, k in pairs:
        if k["kind"] in ("authority", "amounts"):
            probes[k["task"], k["site"], k["state"], k["view"]].append(
                dict(text=m["prompt"], kind=k["kind"], expected=k["expected"]))
    for m, k in base+pairs:
        if k["kind"] not in ("verified", "direct"):
            continue
        t, i, s, v = k["task"], k["site"], k["state"], k["view"]
        record = units[t].setdefault(i, dict(block=k["block"], cells={}))
        state = "verified" if k["kind"] == "verified" else s
        flag = "".join(str(int(k.get(f, False))) for f in ("mirror", "option_flip"))
        name = "/".join([state, v or "-", k["wording"], flag])
        entry = dict(text=m["prompt"], core="family" not in k, expected=k["expected"], worlds=k["worlds"])
        if flag == "00" and v:
            entry["probes"] = probes[t, i, s, v]
        record["cells"][name] = entry
    data = dict(units=units, pairs={t: menus(t) for t in TASKS})
    raw = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")
    return (ROOT/"inspect.html").read_text().replace("__DATA__", raw).encode()
