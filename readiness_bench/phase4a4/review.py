"""Exposed examples for human inspection only. Keep the references off the reader forms."""

from html import escape

from ..artifacts import json_bytes
from ..phase4a3.audit import index
from ..phase4a3.evidence import SCHEMA, parse
from ..phase4a3.review import HEAD, explain
from . import TASKS, VERSION, require, sha, stream

# Selected after examining the synthetic schedule. Keep the two cost pairs on the same portfolio.
# Columns are unit, left, right, question, target should change. No inference depends on this list.
EXAMPLES = (
    (7, "group_all", "group_normal", "Which group governs today?", True),
    (14, "plant_all", "plant_normal", "Both groups agree. Can the plant disagree?", True),
    (4, "plant_normal", "plant_all", "Can the policy change without changing the line?", False),
    (32, "plant_all", "plant_all/unrelated", "Does a live rule in an unrelated group matter?", False),
    (40, "plant_normal", "plant_normal/parent", "Can a parent override the plant?", False),
    (9, "plant_all/dispute", "plant_all/duplicate", "Does repeated opposition outweigh the plant?", False),
    (35, "group_all", "group_all/published_late", "Can the most frequent basis be wrong?", True),
    (12, "group_normal", "group_normal/published_late", "What changes if publication slips?", True),
    (8, "group_all", "group_all/published_late", "Can dates resolve equal counts?", True),
    (48, "group_normal/uncertified", "group_normal", "Does pending certification block action?", True),
    (44, "group_all/uncertified", "group_all", "Must a pending release always stop the decision?", False),
    (18, "plant_all/core/L2", "plant_all", "Does a catalogue supply a new fact?", False),
    (2, "covered", "switch", "Which asset reaches a live contract?", True),
    (5, "covered", "preserve", "What if both exchanged routes still qualify?", False),
    (34, "covered", "switch", "Which family does the primary asset reach?", True),
    (27, "covered", "preserve", "Can a changed family leave coverage intact?", False),
    (25, "unknown", "pending_other", "When does pending coverage matter at a one-pound spread?", True),
    (16, "incomplete", "incomplete_other", "When does an incomplete register matter at a wide spread?", True),
    (28, "covered", "lose_high", "Can an installation expiry reverse the investment?", True),
    (11, "covered", "lose_low", "Can a reduced benefit leave the same best project?", False),
    (30, "covered", "unknown", "What is the effect of pending coverage at ordinary cost?", True),
    (30, "uneconomic", "pending_none", "What is the same change worth at high cost?", False),
    (6, "unknown", "robust", "What if the same absolute margin favours the other facility?", True),
    (37, "switch/switch/L4", "switch", "Can exactly the same relationships be read in both formats?", False),
)


def pick(cells, task, unit, spec):
    state, *rest = spec.split("/")
    default = "core" if task == "anchor" or state in ("unknown", "incomplete", "robust", "uneconomic", "covered") else state
    variant = rest[0] if rest else default
    view = rest[1] if len(rest) > 1 else "L4" if task == "anchor" else "L5"
    return cells[task, unit, state, view, "goal", variant]


def diff(left, right):
    a, b = [parse(m["prompt"])[0] for m, _ in (left, right)]
    require(a.keys() == b.keys(), "mismatched tables in example")
    fields = [r[0]+"."+name+"  "+x+" → "+y
              for t in a for r, s in zip(a[t], b[t], strict=True)
              for name, x, y in zip(SCHEMA[t], r, s, strict=True) if x != y]
    return " · ".join(fields) if fields else "Same facts. Only the format changes."


def packet(rows):
    cells = index(rows)
    html = [HEAD, "<h1>Which facts change the decision?</h1>",
            "<aside><b>Phase 4A.4 · Coordinator copy with answers</b><br>24 exposed comparisons. "
            "These are synthetic reference decisions. No people or models were tested.</aside>",
            "<p>Open each comparison. Work out the left and right answers before revealing the records "
            "that changed and the permitted outcomes. Amber marks changed lines. Pairs 21 and 22 "
            "form a single experiment with two cost schedules and two coverage states.</p>"]
    ids, files, key = [], {}, {}
    forms = [[] for _ in range(8)]
    for pos, (unit, before, after, title, flip) in enumerate(EXAMPLES):
        task = TASKS[pos//12]
        pair = [pick(cells, task, unit, spec) for spec in (before, after)]
        (m, k), (other, new) = pair
        require((k["expected"] != new["expected"]) == flip, f"wrong example {pos+1}")
        ids.append([m["id"], other["id"]])
        if pos in (0, 6, 12, 18):
            html.append("<h2>"+("Policy and priority", "Metric governance", "Coverage and paths",
                                "Shared assets, cost and uncertainty")[pos//6]+"</h2>")
        html.append(f"<details><summary>{pos+1:02} · {escape(title)}</summary>"
                    f"<p>{task.capitalize()} {unit} · {k['block']}</p><section>")
        # Four independently shuffled forms per task. Each member sees one side only.
        offset = stream("blind", pos).randrange(2)
        for side, (message, answer) in enumerate(pair):
            forms[(pos//12)*4 + 2*(pos%2) + (side ^ offset)].append((message, answer))
            lines = set(pair[1-side][0]["prompt"].splitlines())
            body = "\n".join(escape(s) if s in lines else "<mark>"+escape(s)+"</mark>"
                             for s in message["prompt"].splitlines())
            html.append(f"<article><b>{'Right' if side else 'Left'} · {answer['view']}</b><pre>{body}</pre></article>")
        html.append("</section><details><summary>Reveal changes and references</summary><p>"+
                    escape(diff(*pair))+"</p><section><aside>"+explain(k)+"</aside><aside>"+explain(new)+
                    "</aside></section></details></details>")
    require(len({i for pair in ids for i in pair}) == 48, "repeated review side")
    files["private/pairs.json"] = json_bytes(ids, pretty=True)
    files["private/inspect.html"] = ("\n".join(html)+"</body></html>\n").encode()
    for j, items in enumerate(forms):
        code = sha(f"{VERSION}-form-{j}".encode())[:10]
        require(len(items) == len({k["site"] for _, k in items}) == 6, "repeated reader unit")
        stream("form", j).shuffle(items)
        page = [HEAD, f"<h1>Decision exercise · {code}</h1>",
                "<p>Work alone with a calculator on these six fictional cases. For each, record the case "
                "number, one label or SKIP, and anything unclear. Participation is voluntary. Stop at any "
                "time. Use separate paper and include no names or workplace information. This file sends nothing.</p>"]
        key[code] = []
        for n, (message, k) in enumerate(items, 1):
            page.append(f'<article><h2>Case {n}</h2><pre>{escape(message["prompt"])}</pre></article>')
            key[code].append(dict(item=n, id=message["id"], expected=k["expected"]))
        files["blind/"+code+".html"] = ("\n".join(page)+"</body></html>\n").encode()
    files["private/readers.json"] = json_bytes(key, pretty=True)
    return files
