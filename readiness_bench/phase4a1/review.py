"""Independent local clarity forms. Never put correct answers or case metadata in a form."""

from collections import Counter
from html import escape
import json
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..experiment.pilot import sha
from ..phase4a.review import FLAGS, ROOT as PREVIOUS, unique
from .diagnostics import require
from .generate import VERSION, VIEWS, stream
from .panel import load
from .scoring import outcome

# Each rotation uses every view and every case once, without reusing a factory.
CASES = (
    (25, "group_all", "action", "base", "goal"),
    (1, "group_all", "action", "transfer", "goal"),
    (60, "plant_conflict_g2", "action", "base", "steps"),
    (79, "missing", "action", "base", "steps"),
    (27, "group_conflict", "authority", "base", "goal"),
    (52, "plant_normal", "metric", "base", "goal"),
    (5, "boundary_5", "threshold", "boundary", "goal"),
)


def form(code: str, prompts: list[str]) -> bytes:
    template = (PREVIOUS/"form.html").read_text(encoding="utf-8")
    original = "Choose the line requested, or INSUFFICIENT if the evidence cannot establish it."
    require(original in template, "unexpected form template")
    template = template.replace(original, "Enter just the requested answer. Never enter personal details.")
    questions = []
    for i, text in enumerate(prompts):
        controls = (f'<label>Your answer <input type="text" name="q{i}" maxlength="160" '
                    'spellcheck="false" style="font:inherit;width:min(34rem,85%);padding:.5rem"></label>'
                    f' <button type="button" onclick="this.form.elements.q{i}.value=\'SKIP\';update()">Skip</button>')
        questions.append(f'<section hidden><pre>{escape(text)}</pre><fieldset>{controls}'
                         f'<p><label>Was anything unclear? <select name="f{i}">'
                         '<option value="">Select one</option><option value="clear">Everything was clear</option>'
                         '<option value="question">Question or instructions</option>'
                         '<option value="fields">Fields, units or codes</option>'
                         '<option value="relationship">Meter or line relationships</option>'
                         '<option value="policy">Policy, dates or priority</option>'
                         '<option value="format">Layout or readability</option>'
                         '<option value="other">Something else</option></select></label></p></fieldset></section>')
    return template.replace("@CODE@", code).replace("@CASES@", "\n".join(questions)).encode()


def rotations(root: Path, *, loader=load, cases=CASES, version=VERSION):
    panel, _ = loader(root)
    require(len(cases) == len(VIEWS) == len({row[0] for row in cases}), "expected distinct review factories")
    lookup = {(k["site"], k["state"], k["task"], k["variant"], k["guidance"], k["view"]): (p, k)
              for p, k in panel}
    for shift in range(len(VIEWS)):
        selected = [lookup[*case, VIEWS[(i+shift) % len(VIEWS)]] for i, case in enumerate(cases)]
        stream("review", shift).shuffle(selected)
        texts = [p["prompt"] for p, _ in selected]
        blank = sha(form("BLANK", texts))
        codes = [sha(json_bytes([version, blank, n]))[:10].upper() for n in (1, 2)]
        yield codes, selected


def worksheets(root: Path, folder: Path, **options) -> dict:
    pairs = list(rotations(root, **options))
    folder.mkdir(exist_ok=False, parents=True)
    records = []
    for codes, cases in pairs:
        record = {}
        for code in codes:
            filename = f"review-{code}.html"
            raw = form(code, [p["prompt"] for p, _ in cases])
            write_new(folder/filename, raw)
            record[filename] = sha(raw)
        records.append(record)
    return dict(pairs=records, forms=len(pairs)*2, items_per_form=len(VIEWS))


def review(root: Path, paths: list[Path], **options):
    pairs = list(rotations(root, **options))
    known = {code for codes, _ in pairs for code in codes}
    returned = {}
    for path in paths:
        doc = json.loads(path.read_bytes(), object_pairs_hook=unique)
        require(isinstance(doc, dict) and set(doc) == {"form", "choices", "flags"}, "invalid export")
        code = doc["form"]
        require(isinstance(code, str) and code in known and code not in returned, "unknown or duplicate form")
        for field in ("choices", "flags"):
            values = doc[field]
            require(isinstance(values, list) and len(values) == len(VIEWS)
                    and all(isinstance(s, str) for s in values), "incomplete return")
        require(all(flag in FLAGS for flag in doc["flags"]), "unknown clarity flag")
        returned[code] = doc
    issues, totals, clarity = [], Counter(), Counter()
    complete = comparable = disagree = 0
    for codes, cases in pairs:
        complete += all(code in returned for code in codes)
        for i, (_, key) in enumerate(cases):
            replies, reasons = [], []
            for code in codes:
                if code not in returned:
                    continue
                text = returned[code]["choices"][i]
                flag = returned[code]["flags"][i]
                result, parsed = (("skipped", None) if text == "SKIP" else outcome(key, {"response": text}))
                totals[result] += 1
                clarity[flag] += 1
                if parsed is not None:
                    replies.append(parsed)
                if flag != "clear" or result not in ("correct", "correct_abstention", "correct_choice"):
                    reasons.append(dict(code=code, flag=flag, outcome=result))
            if len(replies) == 2:
                comparable += 1
                disagree += replies[0] != replies[1]
            if reasons:
                issues.append(dict(id=key["id"], task=key["task"], view=key["view"], reasons=reasons))
    return dict(purpose="voluntary clarity checks only", returned_forms=len(returned),
                missing=sorted(known-set(returned)), complete_pairs=complete, comparable_items=comparable,
                disagreements=disagree, outcomes=dict(totals), clarity=dict(clarity), inspect=issues,
                inference_authorized=False)
