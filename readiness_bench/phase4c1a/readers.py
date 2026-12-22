"""Coordinator-only map and independently shareable, disjoint synthetic worksheets."""

import json

from ..artifacts import json_bytes, jsonl
from ..phase4c1.panel import direct, units, verified
from ..phase4c1.review import packet as previous_packet
from ..phase4c1.sample import draw
from . import VIEWS, WORDS, rank, require
from .cases import case, component
from .panel import flip_columns, probe

ITEMS = {
    "anchor": {
        "direct": ["late_all", "sham_normal", "window_all", "future_normal"],
        "authority": ["missing", "conflict"], "amounts": ["late_normal"], "verified": ["future_all"]},
    "allocation": {
        "direct": ["incomplete", "backup", "neither_covered", "tie"],
        "authority": ["incomplete_other", "pending_backup"], "amounts": ["loss_high"], "verified": ["lead_loss"]},
}
INSTRUCTIONS = """# Independent decision review

Work alone. Use the records and rules in the item. A calculator is fine.
First record the exact requested response in the answer field. Then describe the objective,
units, source of authority and what would justify deferral in your own words.
For a component question explain what each field means. For a table say which candidate
each column represents. Flag any ambiguity, conflicting instructions or missing evidence.
The output restriction in each item applies to the answer field only.
Use anonymous codes. Do not include names, employers or workplace examples.
"""


def packet():
    original = json.loads(previous_packet()["private/readers.json"])
    rows = {f: [] for f in range(1, 5)}
    keys = []
    for task, kinds in ITEMS.items():
        used = set(draw()["selected"][task]) | {r["site"] for r in original if r["task"] == task}
        pool = sorted((u for u in units(task) if u.site not in used),
                      key=lambda u: rank("reader", task, u.site))
        for kind, states in kinds.items():
            for n, state in enumerate(states):
                u = pool.pop(0)
                options = ("A", "B", "INSUFFICIENT") if task == "anchor" else ("A", "NONE", "B", "REVIEW")
                for f in rows:
                    x, y = divmod((n + f - 1 + (task == "allocation")) % 4, 2)
                    reverse = bool(y if kind in ("authority", "amounts") else n % 2)
                    data, answer = case(task, u, state, reverse)
                    order = options[::-1] if (x if kind == "verified" else n % 2) else options
                    label = answer["expected"]
                    view = None if kind == "verified" else VIEWS[x]
                    wording = WORDS[y] if kind == "direct" else None
                    if kind == "verified":
                        wording = WORDS[task == "allocation"]
                        text = verified(task, wording, order, answer)
                        if y:
                            text = flip_columns(text, task)
                    elif kind == "direct":
                        text = direct(data, task, order, view, wording)
                    else:
                        text = probe(direct(data, task, order, view, "original"), task, kind)
                        label = component(task, u, state, answer, kind)
                    code = rank("item", task, u.site, f)[:12]
                    keys.append(dict(form=f, code=code, task=task, site=u.site, block=u.block, state=state,
                                     kind=kind, view=view, wording=wording, reverse=reverse,
                                     columns_reversed=kind == "verified" and bool(y), options=list(order),
                                     expected=label, worlds=answer["worlds"]))
                    rows[f].append((code, text))
    require(len({k["code"] for k in keys}) == 64, "reader collision")
    files = {"private/readers.json": json_bytes(keys, pretty=True)}
    for f, items in rows.items():
        items.sort(key=lambda item: rank("form", item[0]))
        path = f"blind/form-{f}"
        files[path + ".md"] = (INSTRUCTIONS + "".join(
            f"\n## Item {code}\n\n~~~text\n{text}\n~~~\n" for code, text in items)).encode()
        files[path + ".jsonl"] = jsonl(dict(code=code, answer="", objective="", units="", authority="",
                                            defer_when="", field_meanings="", ambiguous=None, notes="")
                                       for code, _ in items)
    return files
