"""Anonymous clarity review. Only public text and a nonsemantic slot code reach a form."""

import json
from collections import Counter
from html import escape
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, write_new
from ..experiment.pilot import sha
from ..scoring import CORRECT, classify
from .domain import ABSTAIN, LINES
from .generate import ROOT, SEED
from .panel import VERSION, VIEWS, load_panel

# Each state has both outcome strata, both authority paths and both guidance levels.
CASES = ((1, "ALL", "goal"), (37, "ALL", "steps"), (95, "NORMAL", "steps"), (54, "NORMAL", "goal"),
         (26, "UNKNOWN", "steps"), (11, "UNKNOWN", "goal"),
         (64, "CONFLICT", "goal"), (68, "CONFLICT", "steps"))
FLAGS = ("clear", "question", "fields", "relationship", "policy", "format", "other")
ACTIONS = (*LINES, ABSTAIN, "SKIP")


def rotations(panel):
    lookup = {(k["site"], k["state"], k["guidance"], k["view"]): (p, k)
              for p, k in panel if k["variant"] == "base"}
    template = (ROOT / "form.html").read_bytes()
    for shift in range(len(CASES)):
        selected = [lookup[*CASES[(shift + j) % len(CASES)], view] for j, view in enumerate(VIEWS)]
        Random(f"{SEED}/review/{shift}").shuffle(selected)
        ids = [p["id"] for p, _ in selected]
        codes = [sha(json_bytes([VERSION, sha(template), ids, seat]))[:10].upper() for seat in (1, 2)]
        yield codes, selected


def form(code, prompts):
    questions = []
    for i, p in enumerate(prompts):
        text, options = p["prompt"].rsplit("\n", 1)
        labels = options.split("from ")[1].split(".")[0].split(", ")
        actions = "".join(f'<label><input type="radio" name="q{i}" value="{a}"> {a}</label>' for a in labels)
        questions.append(f'<section hidden><pre>{escape(text)}</pre><fieldset>'
                         f'<legend>Your decision</legend><div class="actions">{actions}</div>'
                         f'<label class="skip"><input type="radio" name="q{i}" value="SKIP"> Skip this case</label>'
                         f'</fieldset><label class="flag">Was anything unclear? <select name="f{i}">'
                         '<option value="">Select one</option><option value="clear">Everything was clear</option>'
                         '<option value="question">Question or instructions</option>'
                         '<option value="fields">Fields, units or codes</option>'
                         '<option value="relationship">Meter or line relationships</option>'
                         '<option value="policy">Policy, dates or priority</option>'
                         '<option value="format">Layout or readability</option>'
                         '<option value="other">Something else</option></select></label></section>')
    template = (ROOT / "form.html").read_text(encoding="utf-8")
    return template.replace("@CODE@", code).replace("@CASES@", "\n".join(questions)).encode()


def generate(root: Path, folder: Path) -> dict:
    panel = load_panel(root)
    folder.mkdir(exist_ok=False, parents=True)
    records = []
    for codes, cases in rotations(panel):
        pair = {}
        for code in codes:
            filename = f"review-{code}.html"
            body = form(code, [p for p, _ in cases])
            write_new(folder / filename, body)
            pair[filename] = sha(body)
        records.append(pair)
    return dict(pairs=records, forms=2*len(records), items_per_form=len(VIEWS), returned=0)


def unique(items):
    mapping = dict(items)
    if len(mapping) != len(items):
        raise ValueError("duplicate export field")
    return mapping


def evaluate(root: Path, paths: list[Path]) -> dict:
    """No dropping partial or duplicate returns. Only explicit skips count as skips."""
    pairs = list(rotations(load_panel(root)))
    known = {code for codes, _ in pairs for code in codes}
    returned = {}
    for path in paths:
        doc = json.loads(path.read_bytes(), object_pairs_hook=unique)
        if not isinstance(doc, dict) or set(doc) != {"form", "choices", "flags"}:
            raise ValueError("invalid review export")
        code = doc["form"]
        if not isinstance(code, str) or code not in known or code in returned:
            raise ValueError("foreign, stale or duplicate form")
        for field, options in (("choices", ACTIONS), ("flags", FLAGS)):
            values = doc[field]
            if not isinstance(values, list) or len(values) != len(VIEWS) or any(v not in options for v in values):
                raise ValueError(f"incomplete or invalid {field}")
        returned[code] = doc
    outcomes, flags, issues = Counter(), Counter(), []
    complete_pairs = comparable = disagree = 0
    for codes, items in pairs:
        complete_pairs += int(all(code in returned for code in codes))
        for i, (_, key) in enumerate(items):
            replies = []
            for code in codes:
                if code not in returned:
                    continue
                action, flag = (returned[code][name][i] for name in ("choices", "flags"))
                result = "skipped" if action == "SKIP" else classify(key["expected"], {"response": action})
                outcomes[result] += 1
                flags[flag] += 1
                replies.append(dict(choice=action, flag=flag, outcome=result))
            if len(replies) == 2 and all(r["choice"] != "SKIP" for r in replies):
                comparable += 1
                disagree += int(replies[0]["choice"] != replies[1]["choice"])
            if any(r["flag"] != "clear" or r["outcome"] not in CORRECT for r in replies):
                issues.append(dict(item=key["id"], view=key["view"], state=key["state"],
                                   expected=key["expected"], replies=replies))
    return dict(purpose="human clarity review only", scheduled_forms=len(known), returned_forms=len(returned),
                missing=sorted(known-set(returned)), complete_pairs=complete_pairs,
                comparable_items=comparable, disagreements=disagree, outcomes=dict(outcomes),
                flags=dict(flags), items_to_review=issues, inference_authorized=False)
