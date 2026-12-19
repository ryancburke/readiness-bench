"""A local coordinator's reading copy. Native disclosure controls, no scripts or requests."""

from html import escape
from pathlib import Path

from ..artifacts import write_new
from ..experiment.pilot import sha
from .diagnostics import require
from .panel import load

EXAMPLES = (
    ("parent", "L5", "action", True, "Which group governs?",
     "One parent link changes. Both groups carry the same number of active notices."),
    ("parent", "L4", "action", False, "When should the same intervention leave the answer alone?",
     "The rule changes but the two orderings agree. A reader who always switches will fail here."),
    ("expiry", "L0", "action", True, "Which notice is current?",
     "Day 20 is the reporting date. Moving the exclusive end from 20 to 21 activates a local override."),
    ("local_conflict", "L2", "action", True, "What makes a decision unsupported?",
     "One more plant notice becomes active. Check both admissible policies."),
    ("transfer", "L3", "action", True, "Does a one-day transfer matter?",
     "The same reading changes physical lines. The first assignment row stays fixed."),
    ("reinterpret", "L1", "action", True, "Do the definitions matter?",
     "Every record and identifier stays fixed. The two status definitions exchange meanings."),
    ("catalogue", "L4", "action", False, "Does dictionary order matter?",
     "The two entries change places. Their meanings stay fixed."),
    ("cause", "EDGE", "authority", True, "Missing or conflicting evidence?",
     "Changing a parent link changes which problem needs resolving, even when the action is identical."),
    ("position", "L5", "action", False, "Does evidence placement matter?",
     "The notice block moves to the front. Every line of text is retained."),
)


def answer(key, formatter=str):
    worlds = []
    for w in key["worlds"]:
        values = [str(w["rule"])]
        for col in ("a", "b"):
            e, kg = w[col+"_kwh"], w[col+"_kg"]
            rate = f"{e/kg:.6f}" if kg else "undefined"
            values.append(f"{col.upper()} {e}/{kg} = {rate}")
        worlds.append(" &nbsp; · &nbsp; ".join(values))
    return (f'<b>{escape(formatter(key["expected"]))}</b> &nbsp; {escape(key["authority"])}'
            + "<br>" + "<br>".join(worlds))


def assemble(root: Path, destination: Path):
    panel, links = load(root)
    lookup = {k["id"]: (p["prompt"], k) for p, k in panel}
    examples = []
    for kind, view, task, change, title, note in EXAMPLES:
        link = next(l for l in links if (l["kind"], l["view"], l["task"], l["changes"], l["guidance"])
                    == (kind, view, task, change, "goal"))
        examples.append((title, note, lookup[link["first"]], lookup[link["second"]]))
    for site, title, note in (
        (5, "What disappears when we round?", "Use the exact totals to decide which side of 1 kWh/kg each line falls on."),
        (6, "What if the rates are identical?", "Both lines have the same intensity. Round half up in Wh/kg."),
        (8, "What if a line has no eligible runs?", "An undefined rate and a measured zero require different treatment."),
    ):
        selection = [next((p["prompt"], k) for p, k in panel if k["site"] == site
                          and k["variant"] == "boundary" and k["view"] == "L4" and k["task"] == task)
                     for task in ("metric", "threshold")]
        examples.append((title, note, *selection))

    raw = render(examples)
    write_new(destination, raw)
    return dict(pairs=len(examples), contains_answers=True, sha256=sha(raw))


def render(examples, *, revision="", formatter=str):
    def column(text, key, other):
        lines = [escape(line) if line in other else "<mark>"+escape(line)+"</mark>" for line in text.splitlines()]
        return f'<div><h3>{key["view"]} · {key["task"].capitalize()}</h3><pre>' + "\n".join(lines)+"</pre></div>"

    sections = []
    for i, (title, note, (a, ka), (b, kb)) in enumerate(examples, 1):
        require(ka["site"] == kb["site"], "unpaired inspection")
        cols = column(a, ka, set(b.splitlines())) + column(b, kb, set(a.splitlines()))
        sections.append(f'<details class="pair" {"open" if i == 1 else ""}><summary>{i:02} &nbsp; {title}</summary>'
                        f'<p>Factory {ka["site"]} &nbsp; / &nbsp; {note}</p><article>{cols}</article>'
                        '<details class="key"><summary>Reveal the verified answers</summary><article>'
                        f'<div>{answer(ka, formatter)}</div><div>{answer(kb, formatter)}</div></article></details></details>')
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Phase 4A.1 · Decision pairs</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:3vw;max-width:1600px;background:#f2f5f3;color:#19354a;font:16px/1.5 system-ui,sans-serif}
header{margin-bottom:2rem}small{font-weight:700;letter-spacing:.08em;color:#006653}
h1{font-size:clamp(2rem,4vw,3rem);line-height:1.08;letter-spacing:-.03em;margin:1rem 0}header p{max-width:76ch}
details{border:1px solid #d5dfdb;margin-bottom:.65rem;background:white;border-radius:10px;padding:1rem}
summary{font-size:1.1rem;cursor:pointer;font-weight:650}summary::marker,b{color:#006956}
article{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.25rem}
h3{font-size:.92rem;margin:0;padding:.6rem 0;color:#006956;border-top:3px solid #006956}
article>div+div h3{color:#345c96;border-color:#345c96}
pre{margin:0;white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.55 ui-monospace,Menlo,monospace}
mark{color:#543d00;background:#ffedb4}.key{background:#edf5ef;margin:1rem 0 0}.key article{margin-top:1rem}
@media(max-width:850px){article{grid-template-columns:minmax(0,1fr)}}
</style><header><small>READINESS BENCH &nbsp; / &nbsp; 4A.1 &nbsp; / &nbsp; PRIVATE REVIEW</small>
<h1>When should the decision change?</h1>
<p>Read each pair before revealing its answers. <mark>Amber</mark> marks lines absent from the other case.
Reordered lines remain unmarked. Rates below the prompts are displayed to six decimals.
The reference uses exact arithmetic.</p>
<strong>Coordinator copy with answer keys. Only synthetic cases are shown. No model or human was tested.</strong>
</header>"""
    page = page.replace("4A.1", "4A.1"+revision)
    return (page+"".join(sections)+"</html>\n").encode()
