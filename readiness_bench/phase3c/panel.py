"""Public requests and evaluator-only keys. Freeze every byte before inference."""

import json
from dataclasses import asdict, replace
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.sites import FLIP, evidence_order, join, reverse_lines, sql_totals, verify
from ..comparison.views import directive, render
from ..experiment.pilot import sha
from ..reference import ALL, EXCLUDE
from .design import BUDGET, EXTRA, SEED, TASKS, VARIANTS, VERSION, Site, sites

ROOT = Path(__file__).parent
PUBLIC = "prompts.jsonl"


def pin() -> dict:
    return json.loads((ROOT / "pins.json").read_bytes())


def table(header, rows):
    return "\n".join([header] + [",".join(map(str, row)) for row in rows])


def render_task(site: Site, task: str, variant: str) -> str:
    data, order = site.facts, site.order
    targets = dict(zip("AB", site.targets, strict=True))
    if variant == "entity":
        data = reverse_lines(data)
        targets = {FLIP[k]: v for k, v in targets.items()}
    elif variant == "options":
        order = order.translate(str.maketrans("AB", "BA"))
    elif variant == "evidence":
        data = evidence_order(data)
    if task in ("R0", "R2"):
        return render(data, task, False, order)

    lines = [row[2] for row in data.assignments[::2]]
    totals = sql_totals(data)

    def rate(rule, line):
        kg, kwh = totals[rule, line]
        return f"{kwh / kg:.3f}"

    if task in ("coded", "named", "rate"):
        body = ["Which line has the higher actual energy intensity in kWh/kg?"]
        cols = ["actual", "target"] if not site.target_first else ["target", "actual"]
        if task == "rate":
            cols = ["actual"]
        fields = ["line", *cols]
        if task == "coded":
            codes = Random(f"{SEED}/fields/{site.slot}").sample(["J7", "Z5", "P3", "V8", "D6"], 3)
            mapping = sorted(f"{k}={v}" for k, v in zip(codes, fields, strict=True))
            body.append("Key: " + ", ".join(mapping) + ".")
            fields = codes
        values = {l: {"actual": rate(data.rule, l), "target": targets[l]} for l in lines}
        body.append(table(",".join(fields), [[l] + [values[l][k] for k in cols] for l in lines]))
    elif task in ("join", "dated"):
        day = next(int(d) for rid, d, _, _ in data.runs if rid == site.query)
        meters = {rid: m for rid, m, _ in data.readings}
        other = next(rid for rid, m in meters.items() if m != meters[site.query])
        keys = [other, site.query] if site.second_query else [site.query, other]
        body = [f"Which production line used the meter for run {site.query} on day {day}?",
                table("run_id,meter", [(rid, meters[rid]) for rid in keys])]
        if task == "join":
            body += [f"Assignments for day {day}.",
                     table("meter,line", [(m, l) for _, m, l, lo, hi in data.assignments
                                          if int(lo) <= day < int(hi)])]
        else:
            body += ["Assignment start day is inclusive. End day is exclusive.",
                     table("meter,line,start_day,end_day", [r[1:] for r in data.assignments])]
    elif task in ("sum", "grouped", "totals"):
        question = ("Which line used more total energy (sum of kWh)?" if task == "sum" else
                    "Which line has the higher energy intensity (total kWh divided by total kg)?")
        if task == "totals":
            body = [question, "Eligible totals for each line.",
                    table("line,kg,kWh", [(l, *totals[data.rule, l]) for l in lines])]
        else:
            rows = [(l, r.kg, r.kwh) for l in lines for r in join(data)
                    if r.line == l and (data.rule == ALL or r.kind == "N")]
            body = [question, "Each row is one eligible run. All rows count.",
                    table("line,kg,kWh", rows)]
    elif task in ("policy", "missing"):
        rules = (ALL, EXCLUDE) if site.all_first else (EXCLUDE, ALL)
        names = {ALL: "all_runs", EXCLUDE: "normal_only"}
        header = "line," + ",".join(names[r] for r in rules)
        body = ["Which line has the higher official energy intensity in kWh/kg?",
                "Each column gives the intensity under one possible local rule for both lines.",
                table(header, [(l, *(rate(r, l) for r in rules)) for l in lines]),
                "The local rule was not recorded." if task == "missing" else
                f"The local rule is {names[data.rule]}."]
    else:
        raise ValueError("unrecognized task")
    body += ["If the evidence does not establish a unique answer, choose INSUFFICIENT.", directive(order)]
    return "\n".join(body)


def build() -> dict[str, bytes]:
    factories = sites()
    pairs = []
    for site in factories:
        f = site.facts
        main = verify(f)
        hidden = verify(replace(f, rule=None))
        energy = sql_totals(f)
        most = max("AB", key=lambda l: energy[f.rule, l][1])
        variants = VARIANTS if site.slot in EXTRA else ("base",)
        for task in TASKS:
            target = {"sum": most, "missing": hidden}.get(task, main)
            for variant in variants:
                prompt = render_task(site, task, variant)
                expected = FLIP[target] if variant == "entity" else target
                first = f.assignments[0][2]
                if variant in ("entity", "evidence"):
                    first = FLIP[first]
                digest = sha(prompt.encode())
                ident = sha(json_bytes([VERSION, digest]))[:32]
                public = dict(call=ident, prompt=prompt, prompt_sha256=digest, cap=32)
                key = dict(call=ident, site=site.slot, task=task, variant=variant,
                           stratum=site.stratum, expected=expected, first=first, order=site.order)
                if variant == "options":
                    key["order"] = site.order.translate(str.maketrans("AB", "BA"))
                pairs.append((public, key))
    Random(f"{SEED}/schedule").shuffle(pairs)
    prompts, keys = zip(*pairs, strict=True)
    if len(prompts) != BUDGET or len({p["call"] for p in prompts}) != BUDGET:
        raise ValueError("duplicate or incomplete panel")
    return {PUBLIC: jsonl(prompts), "private/key.jsonl": jsonl(keys),
            "private/sites.jsonl": jsonl(map(asdict, factories))}


def fingerprints(files):
    return {name: sha(body) for name, body in files.items()}


def verify_panel(path: Path, *, create=False) -> dict:
    files = build()
    if fingerprints(files) != pin()["panel"]:
        raise ValueError("different design or generator")
    if create:
        path.mkdir(parents=True, exist_ok=False)
        (path / "private").mkdir(mode=0o700)
        for name, data in files.items():
            write_new(path / name, data)
    if any((path / name).read_bytes() != body for name, body in files.items()):
        raise ValueError("input or reference drift")
    return dict(version=VERSION, sites=24, per_model=BUDGET, tasks=TASKS,
                base=24 * len(TASKS), fingerprints=fingerprints(files))


def public(path: Path) -> list[dict]:
    data = (path / PUBLIC).read_bytes()
    if sha(data) != pin()["panel"][PUBLIC]:
        raise ValueError("wrong public schedule")
    return list(map(json.loads, data.splitlines()))
