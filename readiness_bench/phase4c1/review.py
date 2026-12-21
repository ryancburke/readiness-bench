"""Independent reader forms on units outside the proposed pilot. Do not send evaluator files."""

from ..artifacts import json_bytes, jsonl
from . import TASKS, VIEWS, WORDS, rank, require
from .panel import direct, ticket, units
from .sample import draw, frame

# Cover ambiguity that changes the choice and uncertainty that leaves a unique decision.
STATES = {
    "anchor": ("group_all", "plant_normal", "missing", "missing", "conflict", "conflict"),
    "allocation": ("covered", "expired", "uneconomic", "unknown", "robust", "tie"),
}
INSTRUCTIONS = """# Independent wording review

Work alone and use only the records for each question. You may use a calculator.
For each item first write the answer the business rules require and what quantity
or action is requested. Then describe the units, which source has authority, and
when the decision must be deferred. Flag ambiguous wording or missing information.
The one-label instruction applies to the decision field. The other fields are for review.
Do not include names, company examples or other identifying details.
"""


def packet():
    cases = []
    for task in TASKS:
        unused = {u.site: u for u in units(task) if u.site not in draw()["selected"][task]}
        for n, state in enumerate(STATES[task]):
            eligible = sorted(unused, key=lambda i: rank("reader", task, n, i))
            if task == "anchor" and n >= 2:
                eligible = [i for i in eligible if (len(set(frame()[task, i]["pair"])) == 2) == (n % 2 == 0)]
            unit = unused.pop(eligible[0])
            data, answer = ticket(task, unit, state, False)
            cases.append((task, unit, state, data, answer))
    files, keys = {}, []
    for f in range(4):
        rows = []
        for j, (task, unit, state, data, answer) in enumerate(cases):
            v, w = divmod((j + f) % 4, 2)
            order = tuple(unit.order) if task == "allocation" else tuple(
                "INSUFFICIENT" if s == "I" else s for s in unit.style.order)
            text = direct(data, task, order, VIEWS[v], WORDS[w])
            code = rank("reader-id", f, j)[:12]
            keys.append(dict(code=code, form=f+1, task=task, site=unit.site, state=state,
                             view=VIEWS[v], wording=WORDS[w], expected=answer["expected"]))
            rows.append((code, text))
        rows.sort(key=lambda pair: rank("reader-order", pair[0]))
        files[f"blind/form-{f+1}.md"] = (INSTRUCTIONS + "".join(
            f"\n## Item {code}\n\n~~~text\n{text}\n~~~\n" for code, text in rows)).encode()
        files[f"blind/form-{f+1}.jsonl"] = jsonl(dict(code=c, decision="", goal="", units="", authority="",
                                                       defer_when="", ambiguous=None, notes="") for c, _ in rows)
    require(len({x["code"] for x in keys}) == 48, "reader code collision")
    files["private/readers.json"] = json_bytes(keys, pretty=True)
    return files
