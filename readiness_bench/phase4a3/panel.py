"""Generate complete paired schedules. Verify public decoding against physical source tickets."""

from dataclasses import replace
from functools import lru_cache
from itertools import product

from ..artifacts import json_bytes
from . import GUIDES, PLAN, RISK, SUPPLIED, VERSION, VIEWS, require, sha, stream
from . import allocation, anchor, portfolio
from .evidence import Data, Display, OPTIONS, parse, render, triples

FLIP = {"A":"B","B":"A"}


def component(answer: dict, probe: str) -> str:
    if probe == "authority":
        return answer["authority"]
    if probe == "basis":
        allowed = {w["basis"] for w in answer["worlds"]}
        return allowed.pop() if len(allowed) == 1 else "UNKNOWN"
    if probe.startswith("cover_"):
        active = {probe[-1] in w["eligible"] for w in answer["worlds"]}
        return "UNKNOWN" if len(active)>1 else "YES" if active.pop() else "NO"
    return answer["expected"]


@lru_cache(maxsize=256)
def _solve(records, task: str, lower: bool):
    data = dict(records)
    return anchor.solve(data, lower) if task == "anchor" else allocation.solve(data)


def resolve(text: str):
    data, view, style, note = parse(text)
    module = anchor if style.task == "anchor" else allocation
    if note:
        require(not style.probe and any(module.service(data,k) == note for k in ("join","totals")),
                "invalid service records")
    answer = _solve(tuple(data.items()), style.task, style.lower)
    return data, view, style, dict(answer, expected=component(answer, style.probe))


def checked(unit, state: str, family: str, variant: str, data: Data, style: Display,
            answer: dict, levels=VIEWS, service=""):
    goal = dict(answer, expected=component(answer, style.probe))
    inventory = sha(json_bytes(sorted(triples(data))))
    for view in levels:
        text = render(data, view, style, service)
        seen, label, decoded, verified = resolve(text)
        require((seen, label, decoded) == (data,view,style), "rendering changed facts or conditions")
        require(verified == goal, f"source disagreement at {unit.site} {state} {variant} {view}")
        ident = sha((VERSION+"\n"+text).encode())[:32]
        key = dict(id=ident, task=style.task, site=unit.site, block=unit.block, state=state,
                   family=family, variant=variant, guidance=style.guide, view=view, inventory=inventory,
                   order=style.order if not style.probe else (), **goal)
        yield dict(id=ident, prompt=text), key


def swap(data, truth):
    changed = {kind:tuple(tuple(FLIP.get(x,x) for x in row) for row in table) for kind,table in data.items()}
    worlds = []
    for w in truth["worlds"]:
        rev = dict(w, choice=FLIP.get(w["choice"], w["choice"]))
        if "net" in w:
            rev.update(eligible=sorted(FLIP[s] for s in w["eligible"]), net={FLIP[s]:v for s,v in w["net"].items()})
        else:
            rev.update(a_kg=w["b_kg"], a_kwh=w["b_kwh"], b_kg=w["a_kg"], b_kwh=w["a_kwh"])
        worlds.append(rev)
    return changed, dict(truth, expected=FLIP.get(truth["expected"],truth["expected"]), worlds=worlds)


def controls(unit, state, data, style, answer):
    choices = style.order
    target = lambda label, d, s, y: checked(unit,state,"presentation",label,d,s,y)
    yield from target("options", data, replace(style,order=choices[1:]+choices[:1]), answer)
    yield from target("wording", data, replace(style,alternate=not style.alternate), answer)
    yield from target("rows", {k:v[::-1] for k,v in data.items()}, style, answer)
    yield from target("position", dict(reversed(data.items())), style, answer)
    other, truth = swap(data, answer)
    yield from target("entity", other, style, truth)
    if style.task == "anchor":
        _, truth = anchor.source(unit,state,lower=True)
        yield from target("direction", data, replace(style,lower=True), truth)
        names = {code:"ALL" if definition == "both" else "NORMAL" for code,definition in data["Rule"]}
        named = {k:tuple(tuple(names.get(x,x) for x in r) for r in v) for k,v in data.items()}
        yield from target("named", named, style, answer)
        reverse = tuple((name, "production" if value=="both" else "both") for name,value in data["Rule"])
        _, truth = anchor.source(unit, "group_normal" if state=="group_all" else "group_all")
        yield from checked(unit,state,"meaning","reinterpret",dict(data,Rule=reverse),style,truth)
    for view, variant in (("L4","labelled"),("L4","spaced"),("L5","compact")):
        yield from checked(unit,state,"packing",variant,data,replace(style,packing=variant),answer,[view])


def probes(unit, state, data, style, answer):
    labels = ("authority","basis") if style.task == "anchor" else ("cover_A","cover_B")
    for probe in labels:
        if probe == "basis" and state.startswith("plant"):
            continue
        if probe == "authority" and state == "uncertified":
            continue
        question = Display(style.task, OPTIONS[style.task], probe=probe)
        yield from checked(unit,state,"probe",probe,data,question,answer,RISK)


def generate(unit, task):
    module = anchor if task=="anchor" else portfolio
    solver = anchor if task=="anchor" else allocation
    style = module.display(unit)
    diagnostic = (unit.site-1)%6 == 0
    for state in PLAN[task+"_states"]:
        data, answer = module.source(unit,state)
        for guide in GUIDES:
            yield from checked(unit,state,"matched","core",data,replace(style,guide=guide),answer)
        if diagnostic:
            yield from probes(unit,state,data,style,answer)
            if state in ("group_all","group_normal","covered","unknown","uneconomic","expired"):
                yield from controls(unit,state,data,style,answer)
        for mode,view in product(("join","totals"), ("L4","L5")):
            note = solver.service(data, mode)
            yield from checked(unit,state,"service",mode,data,style,answer,[view],note)
        if task == "anchor" and state in SUPPLIED:
            family = "priority" if state.startswith("plant") else "revision"
            for edit in PLAN[family]:
                altered, truth = anchor.source(unit,state,edit)
                yield from checked(unit,state,family,edit,altered,style,truth,RISK)
                if diagnostic and state=="group_all" and edit=="uncertified":
                    yield from probes(unit,edit,altered,style,truth)
    if task == "anchor":
        for variant in PLAN["repair"]:
            data, answer = anchor.source(unit,"group_all",variant)
            yield from checked(unit,"group_all","repair",variant,data,style,answer,RISK)
    else:
        for variant in PLAN["network"]:
            data, answer = portfolio.source(unit,variant)
            yield from checked(unit,variant,"network",variant,data,style,answer,RISK)


def build():
    schedule, seen = [], set()
    for task, units in (("anchor",anchor.factories()), ("allocation",portfolio.portfolios())):
        for unit in units:
            for msg,k in generate(unit,task):
                require(msg["id"] not in seen, f"duplicate prompt at {task} {unit.site} {k['state']} {k['variant']}")
                seen.add(msg["id"])
                schedule.append((msg,k))
    stream("schedule").shuffle(schedule)
    return schedule
