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


def inspector(pairs):
    """Private field guide. A standalone HTML file with no network or asset dependencies."""
    groups = {}
    for msg, key in pairs:
        t, i, s = key["task"], key["site"], key["state"]
        spec = groups.setdefault(t, {}).setdefault(i, {}).setdefault(s, {})
        label = "/".join(x for x in (key["kind"], key["view"], key["wording"]) if x)
        spec[label] = dict(text=msg["prompt"], answer=key["expected"])
        if key["kind"] == "direct":
            spec["reference"] = dict(expected=key["expected"], worlds=key["worlds"])
            spec["block"] = key["block"]
    payload = json_bytes(groups).decode().replace("<", "\\u003c")
    return ("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Readiness Bench · Phase 4C.1 review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f5ee;color:#153431;font:16px/1.5 system-ui,sans-serif}
main{max-width:1510px;margin:auto;padding:3vw}h1{font:normal clamp(30px,4vw,48px) Georgia,serif;margin:12px 0}
header{border-top:4px solid #14695b;padding-top:16px}small,label{font:600 12px/1.6 system-ui,sans-serif;text-transform:uppercase;letter-spacing:.08em}
aside{background:#ffedc5;padding:12px 16px;border-left:4px solid #a85814;margin-bottom:20px}
nav,.comparison{display:flex;flex-wrap:wrap;gap:14px;margin:18px 0}label{flex:1}
select,button{display:block;color:inherit;font:500 15px system-ui;background:white;border:1px solid #94aaa1;
border-radius:5px;width:100%;padding:10px;min-width:145px}button{width:auto;cursor:pointer;background:#195c50;color:white}
article,details{border:1px solid #cfd7ce;background:#fff;border-radius:8px;padding:18px;min-width:0}
article{flex:1 1 415px}summary{cursor:pointer;font-weight:650}h2{font-size:19px;margin:0 0 10px}
h3{font-size:15px;margin-bottom:5px;color:#226251}pre{font:14px/1.52 ui-monospace,monospace;white-space:pre-wrap;
overflow-wrap:anywhere;margin:10px 0}#note{color:#375a50}mark{background:#fff0bf;color:inherit}
details{margin-top:12px}#key{border-color:#ad7532}blockquote{margin:0 0 18px;font:21px/1.4 Georgia,serif}
</style></head><body><main>
<header><small>Readiness Bench &nbsp; / &nbsp; Phase 4C.1 &nbsp; / &nbsp; Design 1.1</small>
<h1>What changes between the two decisions?</h1>
<aside>Coordinator copy with answer keys. Keep private. No inference has been run on this panel.</aside></header>
<p>Choose one of 168 cases from 24 units. Compare the same facts in a typed dictionary and a governed catalogue.
The controls expose the alternate wording and the separate diagnostic requests. The two questions below use identical evidence.</p>
<nav>
<label>Decision<select id="task"><option value="anchor">Energy intensity</option><option value="allocation">Investigation slot</option></select></label>
<label>Unit<select id="unit"></select></label><label>Condition<select id="state"></select></label>
<label>Question<select id="word"><option value="original">Original</option><option value="alternate">Alternate</option></select></label>
</nav>
<p id="note"></p>
<details open><summary>Compare the wording</summary>
<h3>Original</h3><blockquote id="before"></blockquote><h3>Alternate</h3><blockquote id="after"></blockquote></details>
<details id="key"><summary>Reveal the reference action and possible cases</summary><pre id="truth"></pre></details>
<details id="diag"><summary>Inspect the six independent diagnostic prompts for this unit</summary>
<p id="which"></p><div id="probes"></div></details>
<div class="comparison"><article><h2>L2 · Typed dictionary</h2><pre id="left"></pre></article>
<article><h2>L4 · Governed catalogue</h2><pre id="right"></pre></article></div>
<p>Amber highlights show the metadata passages that vary. Policy rules, records and option order are held fixed.
In the allocation key, divide integer net values by 10,000 for pounds. Wording and human validity remain under review.</p>
</main><script id="data" type="application/json">""" + payload + r"""</script>
<script>
const el = id => document.getElementById(id);
const db = JSON.parse(el("data").textContent);
const units = () => db[el("task").value];
const cases = () => units()[el("unit").value];
function options(id,values) {
  el(id).replaceChildren(...values.map(v=>new Option(v.replaceAll("_"," "),v)));
}
function display(id,raw){
  const node=el(id);
  const start=raw.indexOf(raw.includes("Run grain")?(raw.includes("Run.meter + day")?"Run.meter + day":"A meter has"):(raw.includes("Site.primary ->")?"Site.primary ->":"A Link connects"));
  const end=raw.indexOf("Dictionary |",start);
  const mark=document.createElement("mark");mark.textContent=raw.slice(start,end);
  node.replaceChildren(raw.slice(0,start),mark,raw.slice(end));
}
function change(){
  const state=el("state").value, item=cases()[state], word=el("word").value;
  el("note").textContent="Generator block · "+item.block+"    /    Direct comparison · goal only";
  el("before").textContent=item["direct/L2/original"].text.split("\n")[0];
  el("after").textContent=item["direct/L2/alternate"].text.split("\n")[0];
  display("left",item["direct/L2/"+word].text);display("right",item["direct/L4/"+word].text);
  el("key").open=false;el("diag").open=false;
  el("truth").textContent=JSON.stringify(item.reference,null,2);
  const diag=Object.keys(cases()).find(s=>cases()[s]["amounts/L2"]);
  el("which").textContent="Diagnostic condition for this unit · "+diag.replaceAll("_"," ");
  el("probes").replaceChildren();
  for(const name of ["authority/L2","authority/L4","amounts/L2","amounts/L4","verified/original","verified/alternate"]){
    const row=cases()[diag][name], box=document.createElement("details");
    const head=document.createElement("summary"), pre=document.createElement("pre");
    head.textContent=name;pre.textContent=row.text+"\n\nReference response · "+row.answer;
    box.append(head,pre);el("probes").append(box);
  }
}
function unitChange(){options("state",Object.keys(cases()).sort());el("state").value=Object.keys(cases()).find(s=>cases()[s]["amounts/L2"]);change()}
function taskChange(){options("unit",Object.keys(units()));unitChange()}
el("task").onchange=taskChange;el("unit").onchange=unitChange;el("state").onchange=change;el("word").onchange=change;taskChange();
</script></body></html>
""").encode()
