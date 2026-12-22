"""One shared prospective schedule. Original cells are referenced, never reissued."""

from collections import Counter
from itertools import product
import json

from ..artifacts import json_bytes, jsonl
from ..phase4a3.evidence import triples
from ..phase4c1.__main__ import package as original_package
from ..phase4c1.layout import presentations
from ..phase4c1.panel import PUBLIC, PRIVATE, REQUEST, direct, units, verified
from . import BASE, PLAN, TASKS, VIEWS, WORDS, check_lock, rank, require, sha
from .cases import case, component

DIRECTIVES = {
    ("anchor", "authority"): (
        "Return exactly two space-separated labels. First use GROUP_ALL, GROUP_NORMAL, PLANT_ALL, "
        "PLANT_NORMAL, GROUP_CONFLICT or MISSING for the governing source and rule. "
        "ALL includes both statuses. NORMAL includes production only. Use GROUP_CONFLICT for "
        "opposing applicable group rules and MISSING for no applicable notice. Then give gross or net."),
    ("allocation", "authority"): (
        "Return exactly two space-separated labels for A then B. Use YES for proven coverage, "
        "NO for proven absence of coverage and UNKNOWN when coverage is unresolved."),
    ("anchor", "amounts"): (
        "Return exactly eight space-separated integers. Give A kWh, A kg, B kWh, B kg including "
        "both statuses, then the same four for production only. Apply the certified energy basis "
        "to both calculations regardless of which inclusion rule governs."),
    ("allocation", "amounts"): (
        "Return exactly two space-separated integers in GBP for A then B, before coverage. "
        "Give negative amounts with a minus sign. Omit currency symbols and thousands separators."),
}


def probe(body, task, kind):
    q = REQUEST[task, kind][0]
    header, records = body.split("\nRecords Table\n")
    # Remove the action instruction and the final options. Preserve all facts and shared definitions.
    lines = header.splitlines()
    require(lines[-1].startswith("Choose "), "unrecognised decision rule")
    return "\n".join([q, *lines[1:-1], "Records Table", *records.splitlines()[:-1], DIRECTIVES[task, kind]])


def flip_columns(prompt, task):
    lines = prompt.splitlines()
    size = 1 if task == "anchor" else 2
    for i in range(3, len(lines)-1):
        label, *values = lines[i].split()
        require(len(values) == 2*size, "invalid verified pair")
        lines[i] = " ".join([label, *values[size:], *values[:size]])
    return "\n".join(lines)


def original():
    check_lock()
    files, decision = original_package()
    require(decision["previous_pair"] == "failed_hold" and decision["generation_budget"] == 0,
            "historical hold changed")
    pairs = list(zip(*(map(json.loads, files[p].splitlines()) for p in (PUBLIC, PRIVATE)), strict=True))
    require(len(pairs) == PLAN["original_per_model"], "lost original denominator")
    return pairs


def full_cells(task, u, config, state, data, answer):
    """Yield family, kind, view, wording, row/column and option flags, public text and target."""
    order = config["options"]
    for v in VIEWS:
        if state in PLAN["added"][task]:
            for w in WORDS:
                yield "direct", "direct", v, w, False, False, direct(data, task, order, v, w), answer["expected"]
        for kind in ("authority", "amounts"):
            if state in PLAN[kind][task]:
                message = probe(direct(data, task, order, v, "original"), task, kind)
                yield kind, kind, v, None, False, False, message, component(task, u, state, answer, kind)
    for flip, options in ((False, True), (True, False), (True, True)):
        seq = order[::-1] if options else order
        if task == "allocation" and state in PLAN["site_order"]:
            records = dict(data, Site=data["Site"][::-1]) if flip else data
            for v, w in product(VIEWS, WORDS):
                message = direct(records, task, seq, v, w)
                yield "site_order", "direct", v, w, flip, options, message, answer["expected"]
        if state == config["diagnostic"]:
            for w in WORDS:
                message = verified(task, w, seq, answer)
                if flip:
                    message = flip_columns(message, task)
                yield "verified_order", "verified", None, w, flip, options, message, answer["expected"]


def schedule(base):
    check_lock()
    layout = presentations()
    anchors = {(k["task"], k["site"], k["state"], k["kind"], k["view"], k["wording"]): k
               for _, k in base}
    pairs = []
    for task in TASKS:
        for unit in units(task):
            if unit.site not in layout[task]:
                continue
            config = layout[task][unit.site]
            for state in BASE["states"][task] + PLAN["added"][task]:
                data, answer = case(task, unit, state, config["reverse"])
                inventory = sha(json_bytes(sorted(triples(data))))
                if state in BASE["states"][task]:
                    old = anchors[task, unit.site, state, "direct", "L2", "original"]
                    require((old["inventory"], old["worlds"], old["expected"]) ==
                            (inventory, answer["worlds"], answer["expected"]), "changed core")
                for family, kind, view, word, flip, options, text, target in full_cells(
                        task, unit, config, state, data, answer):
                    ident = sha((PLAN["version"] + "\n" + text).encode())[:32]
                    anchor_id = None
                    if family.endswith("_order"):
                        anchor_id = anchors[task, unit.site, state, kind, view, word]["id"]
                    order = config["options"][::-1] if options else config["options"]
                    key = dict(id=ident, family=family, task=task, block=unit.block, site=unit.site,
                               state=state, kind=kind, view=view, wording=word, mirror=flip,
                               option_flip=options, order=list(order) if kind in ("direct", "verified") else [],
                               core_anchor=anchor_id, inventory=inventory, expected=target, worlds=answer["worlds"])
                    pairs.append((dict(id=ident, prompt=text), key))
    pairs.sort(key=lambda pair: rank("order", pair[0]["id"]))
    require(Counter(k["family"] for _, k in pairs) == PLAN["extra_per_model"], "wrong supplement size")
    for field in ("prompt", "id"):
        require(len({m[field] for m, k in base + pairs}) == len(base) + len(pairs), "duplicate " + field)
    return pairs


def streams(pairs):
    return {PUBLIC: jsonl(m for m, _ in pairs), PRIVATE: jsonl(k for _, k in pairs)}
