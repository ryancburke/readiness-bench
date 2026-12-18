"""Build anonymous, offline worksheets and score their exported choices separately."""

import json
from collections import Counter
from html import escape
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, write_new
from ..experiment.pilot import sha
from ..phase3d import panel as previous
from ..phase3d.design import RULES
from ..reference import ABSTAIN, ACTIONS
from ..scoring import classify
from .design import SEED
from .panel import ROOT, build, pin

VIEWS = ("raw", "rates", "compact", "guided")
# Three groups of four, each spanning AA, AB, BA, BB. Each order appears twice.
GROUPS = tuple(tuple(8 * (g + 3 * (j % 2)) + 2 * j + (1 + (j // 2 + g) % 2)
                     for j in range(4)) for g in range(3))


def cases():
    sources = {}
    for old, files in ((True, previous.build()), (False, build())):
        hashes = previous.pin()["panel"] if old else pin()["panel"]
        if {name: sha(b) for name, b in files.items()} != hashes:
            raise ValueError("review sources differ from the frozen panels")
        text = map(json.loads, files["prompts.jsonl"].splitlines())
        keys = map(json.loads, files["private/key.jsonl"].splitlines())
        for msg, key in zip(text, keys, strict=True):
            if key["variant"] != "base" or (old and key["schema"] != "named"):
                continue
            view = key["compute"] if old else key["task"]
            if view in VIEWS:
                sources[view, key["site"], key["rule"]] = key | dict(prompt=msg["prompt"])
    return sources


def forms():
    source = cases()
    designs = list(product(VIEWS, range(3)))
    Random(f"{SEED}/forms").shuffle(designs)
    for n, (view, shift) in enumerate(designs, 1):
        records = [source[view, site, RULES[(i + shift) % 3]]
                   for i, group in enumerate(GROUPS) for site in group]
        Random(f"{SEED}/rotation/{shift}").shuffle(records)
        yield f"F{n:02}", view, records


def render(form, records):
    questions = []
    for i, row in enumerate(records, 1):
        prompt, _ = row["prompt"].rsplit("\n", 1)
        options = [ABSTAIN if c == "I" else c for c in row["order"]]
        buttons = "".join(f'<label><input type="radio" name="q{i}" value="{a}" required> {a}</label>'
                          for a in options)
        questions.append(f'<fieldset><legend>Case {i:02} of 12</legend><pre>{escape(prompt)}</pre>'
                         f'<div class="choices">{buttons}</div>'
                         f'<label class="note"><input type="checkbox" name="flag{i}"> '
                         'The wording or data display was unclear</label></fieldset>')
    template = (ROOT / "worksheet.html").read_text(encoding="utf-8")
    return template.replace("@FORM@", form).replace("@CASES@", "\n".join(questions)).encode()


def generate(folder: Path) -> dict:
    folder.mkdir(exist_ok=False, parents=True)
    hashes = {}
    for name, _, records in forms():
        data = render(name, records)
        write_new(folder / f"{name}.html", data)
        hashes[name] = sha(data)
    return dict(cases_per_form=12, files_sha256=hashes)


def _unique(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("duplicate response key")
    return obj


def score_sheet(path: Path) -> dict:
    record = json.loads(path.read_bytes(), object_pairs_hook=_unique)
    if type(record) is not dict or set(record) != {"form", "choices", "unclear"}:
        raise ValueError("expected a worksheet export")
    forms_by_name = {n: (view, rows) for n, view, rows in forms()}
    name, choices, flags = record["form"], record["choices"], record["unclear"]
    if (type(name) is not str or name not in forms_by_name
            or type(choices) is not list or type(flags) is not list or len(choices) != 12 or len(flags) != 12
            or any(c not in ACTIONS for c in choices) or any(type(x) is not bool for x in flags)):
        raise ValueError("incomplete or invalid worksheet")
    view, rows = forms_by_name[name]
    counts = Counter(classify(row["expected"], {"response": choice})
                     for row, choice in zip(rows, choices, strict=True))
    return dict(form=name, view=view, scheduled=12, outcomes=dict(counts),
                unclear_cases=[n for n, flag in enumerate(flags, 1) if flag],
                response_sha256=sha(json_bytes(record)))
