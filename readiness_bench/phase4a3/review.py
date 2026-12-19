"""Static offline inspection. Answer-bearing material and independent reader materials never mix."""

from html import escape
from itertools import product

from ..artifacts import json_bytes
from ..phase4a2.generate import make
from . import PLAN, VERSION, VIEWS, require, sha, stream
from . import anchor, portfolio
from .audit import index
from .evidence import render
from .panel import resolve

HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Readiness Bench · Decision review</title>
<style>
*{box-sizing:border-box}body{font:17px/1.5 system-ui,sans-serif;color:#142f38;background:#faf9f5;
max-width:1380px;padding:2rem clamp(1rem,4vw,4rem);margin:auto}h1,h2{font:500 2.4rem/1.15 Georgia,serif}
h2{font-size:1.55rem}header{color:#006659;letter-spacing:.1em;font-size:.81rem;font-weight:bold}
summary{cursor:pointer;font-weight:650}summary:focus-visible{outline:2px solid teal}p{max-width:80ch}
details{border-top:1px solid #b6cac5;padding:1rem 0}article{min-width:0}section{display:grid;gap:1rem;
grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr))}pre{padding:1rem;background:white;
white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.55 ui-monospace,Menlo,monospace}
mark{background:#ffedc1}aside{background:#e5f1ed;padding:1rem;margin:1rem 0}ol{line-height:1.9}
@media print{body{padding:0}pre{font-size:10pt}article{break-before:page}details>*{display:block}}
</style><body><header>READINESS BENCH &nbsp; / &nbsp; SYNTHETIC DEVELOPMENT</header>"""

# Chosen after inspection for mechanism review only. No population inference from these examples.
PAIRS = [
    ("anchor",7,"Which group governs on report day?", "group_all", "group_normal"),
    ("anchor",31,"Can a single plant rule override one opposing notice?", "group_normal", "plant_all"),
    ("anchor",7,"Can repeated parent notices overturn the plant?", "plant_normal", "plant_normal/duplicate"),
    ("anchor",31,"Does an unrelated expiry matter?", "plant_all", "plant_all/irrelevant"),
    ("anchor",7,"Can the parent dispute block a plant rule?", "plant_normal/absent", "plant_normal/dispute"),
    ("anchor",8,"May the team use a publication from tomorrow?", "group_all", "group_all/published_late"),
    ("anchor",31,"What if the release is not yet effective?", "group_all", "group_all/future_start"),
    ("anchor",8,"Can pending certification change our choice?", "group_all/uncertified", "group_all"),
    ("anchor",7,"Must every pending certificate force review?", "group_all/uncertified", "group_all"),
    ("anchor",1,"Do the two meter logs disagree about the action?", "group_all/east", "group_all/west"),
    ("anchor",4,"Can a pending reading still support action?", "group_all/pending", "group_all/west"),
    ("anchor",7,"Does a catalogue change the available evidence?", "group_all/core/L2", "group_all/core/L4"),
    ("anchor",7,"How much work do the computed records perform?", "group_all/join", "group_all/totals"),
    ("allocation",25,"Does one expired contract change the best investment?", "covered", "expired"),
    ("allocation",25,"Can an alternative path restore eligibility?", "expired/core/L5", "backup/core/L5"),
    ("allocation",1,"What does an absent contract mean?", "complete/complete", "incomplete"),
    ("allocation",25,"Does uncertainty about eligibility change the optimum?", "unknown", "robust"),
    ("allocation",1,"Does a duplicate link inflate savings?", "covered", "shared_twice/shared_twice"),
    ("allocation",25,"Which tariff was knowable at decision time?", "late_tariff/late_tariff", "tariff/tariff"),
    ("allocation",1,"When is no investment the right decision?", "uneconomic", "unknown"),
    ("allocation",25,"How should we handle a positive tie?", "tie/tie", "downtime/downtime"),
    ("allocation",25,"Are these two formats equally informative?", "covered/core/L4", "covered/core/L5"),
    ("allocation",25,"Can we reverse the length ordering?", "covered/spaced/L4", "covered/core/L5"),
    ("allocation",25,"What remains after joins and arithmetic?", "expired/join/L5", "expired/totals/L5"),
]


def explain(k):
    first = "Action "+k["expected"]
    if "authority" in k:
        first += " · "+k["authority"]
    content = [first]
    for w in k["worlds"]:
        if "net" in w:
            money = " · ".join(f"{s} £{w['net'][s]/10000:,.2f}" for s in ("A","B"))
            desc = f"Eligible {', '.join(w['eligible']) or 'none'} · {money}"
        else:
            desc = (f"{w['basis']} · {w['rule']} · A {w['a_kwh']}/{w['a_kg']} · "
                    f"B {w['b_kwh']}/{w['b_kg']}")
        content.append(desc+" → "+w["choice"])
    return "<br>".join(map(escape,content))


def inspection(rows):
    cells = index(rows)
    html = [HEAD,"<h1>When should the decision change?</h1>",
            "<aside><b>Coordinator copy · Contains answers.</b> Do not give this page to blinded readers. "
            "These 24 pairs illustrate constructed cases. There are no model results.</aside>",
            "<p>Open a pair, solve each side independently, then reveal both references. Amber identifies "
            "lines unique to a side. For the graph and catalogue comparison, check fields, dates and "
            "paths even where grouping differs. A larger line ratio alone cannot justify funding.</p>"]
    ids = []
    for j,(task,unit,title,left,right) in enumerate(PAIRS,1):
        def pick(spec):
            parts = spec.split("/")
            s,v,view = (parts+["core","L4"][len(parts)-1:])[:3]
            return cells[task,unit,s,view,"goal",v]
        pair = [pick(left),pick(right)]
        html.append(f"<details><summary>{j:02} · {escape(title)}</summary>"
                    f"<p>{task.capitalize()} {unit} · {pair[0][1]['block']}</p><section>")
        for pos,(m,k) in enumerate(pair):
            other = set(pair[1-pos][0]["prompt"].splitlines())
            body = "\n".join(escape(s) if s in other else "<mark>"+escape(s)+"</mark>"
                             for s in m["prompt"].splitlines())
            html.append(f"<article><b>{'Left' if not pos else 'Right'} · {k['view']}</b><pre>{body}</pre></article>")
        html.append("</section><details><summary>Reveal the two references</summary><section>"+
                    "".join("<aside>"+explain(k)+"</aside>" for _,k in pair)+"</section></details></details>")
        ids.append([m["id"] for m,k in pair])
    return {"private/inspect.html":("\n".join(html)+"</body></html>\n").encode(),
            "private/pairs.json":json_bytes(ids,pretty=True)}


def reader_items(task):
    """Separate development examples. No reader receives two versions of the same situation."""
    for j in range(7):
        if task=="anchor":
            site = make(201+j,PLAN["anchor_blocks"][j%2],tuple(("AB","BA","AA","BB")[j%4]),
                        stream("blind",j).choice(("ABI","AIB","BIA","BAI","IAB","IBA")),
                        ("wide","wide"),False,j%2==0,VERSION+"-readers")
            state, edit = [("plant_all","duplicate"),("group_all","core"),("group_normal","uncertified"),
                           ("missing","core"),("conflict","core"),("group_all","pending"),("plant_normal","core")][j]
            yield (*anchor.source(site,state,edit),anchor.display(site))
        else:
            rng = stream("reader",j)
            unit = portfolio.Portfolio(201+j,PLAN["allocation_blocks"][j%2],rng.choice(("A","B")),
                tuple(rng.sample(("A","B","NONE","REVIEW"),4)),rng.randint(17,26))
            state = ("unknown","backup","uneconomic","robust","covered","expired","shared_twice")[j]
            yield (*portfolio.source(unit,state),portfolio.display(unit))


def blind(rows):
    main = {msg["prompt"] for msg,k in rows}
    forms, key = {}, {}
    for task in ("anchor","allocation"):
        items = list(reader_items(task))
        for rotation in range(7):
            code = sha(f"{VERSION}-{task}-{rotation}".encode())[:10]
            body = [HEAD,"<h1>Independent clarity exercise</h1>",
                    f"<p>Form {code} · Seven fictional cases. Work alone with paper and a calculator. "
                    "You may skip a question or stop. On separate paper record the item number, your one "
                    "choice or SKIP, and any unclear instruction. Include no personal or employer details. "
                    "This file sends nothing. Return feedback only if you wish.</p>"]
            key[code]=[]
            for pos,j in enumerate(stream(task,rotation).sample(range(7),7),1):
                data, answer, style = items[j]
                view = VIEWS[(j+rotation)%7]
                text = render(data,view,style)
                require(text not in main and resolve(text)[3]==answer, "reader overlap or answer drift")
                body.append(f"<article><h2>Case {pos}</h2><pre>{escape(text)}</pre></article>")
                key[code].append(dict(item=j,view=view,expected=answer["expected"],task=task))
            forms["blind/"+code+".html"]=("\n".join(body)+"</body></html>\n").encode()
    forms["private/readers.json"]=json_bytes(key,pretty=True)
    return forms
