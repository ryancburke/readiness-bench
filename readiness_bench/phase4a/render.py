"""Seven complete presentation formats. Accept only projected evidence and display choices."""

from dataclasses import dataclass

from . import vocabulary as v
from .domain import ABSTAIN, RULES, Evidence


@dataclass(frozen=True)
class Display:
    order: str
    steps: bool = False
    lower: bool = False
    names: tuple[str, str] = RULES
    energy_first: bool = False
    swap_status: bool = False
    swap_codes: bool = False


def tables(data: Evidence, level: int, style: Display) -> list[str]:
    rule = dict(zip(RULES, style.names, strict=True))
    text = [v.NOTES if level < 2 else v.DICTIONARY, v.relationships(data.meters, level < 3)]
    if level < 4:
        text.extend((v.LINEAGE, v.POLICY.format(all=style.names[0], normal=style.names[1]), v.RESOLUTION))
    else:
        text += [v.CATALOG, v.RULE_HEADER, f"{style.names[0]} | {v.BOTH}", f"{style.names[1]} | {v.ONLY}"]
    codes, status = {}, {}
    if level == 0:
        codes = dict(zip(v.FIELDS, v.CODES, strict=True))
        if style.swap_codes:
            codes["output_kg"], codes["energy_kWh"] = codes["energy_kWh"], codes["output_kg"]
        status = dict(zip(("production", "changeover"), "QP" if style.swap_status else "PQ", strict=True))
        text.append("Legend " + " ".join(sorted(f"{b}={a}" for a, b in (codes | status).items())))
    rows = {
        "Runs": [(r.id, r.meter, r.day, status.get(r.status, r.status), r.kg, r.kwh) for r in data.runs],
        "Assignments": data.assignments,
        "Plants": [("P1", data.parent, data.report)],
        "Notices": [(*n[:-1], rule[n.rule]) for n in data.notices],
    }
    for name, fields in v.TABLES.items():
        order = list(range(len(fields)))
        if name == "Runs" and style.energy_first:
            order[-2:] = [5, 4]
        text += [name, " ".join(codes.get(fields[i], fields[i]) for i in order)]
        text.extend(" ".join(str(row[i]) for i in order) for row in rows[name])
    return text


def graph(data: Evidence, style: Display) -> list[tuple[str, str, str]]:
    """One typed, directed assertion per triple. No calculated join, winner or closure."""
    rule = dict(zip(RULES, style.names, strict=True))
    triples = []

    def node(subject, kind, **properties):
        triples.append((subject, "type", kind))
        triples.extend((subject, p, str(o)) for p, o in properties.items())

    for r in data.runs:
        values = dict(output_kg=r.kg, energy_kWh=r.kwh)
        if style.energy_first:
            values = dict(reversed(values.items()))
        node(r.id, "Run", meter=r.meter, day=r.day, status=r.status, **values, source="MES")
    for a in data.assignments:
        node(a.id, "Assignment", meter=a.meter, line=a.line, start=a.start, end=a.end, source="Roster")
    for name in data.meters:
        node(name, "Meter")
    for name in ("A", "B"):
        node(name, "Line", plant="P1")
    for name in ("G1", "G2"):
        node(name, "Group")
    node("P1", "Plant", parent=data.parent, reportDay=data.report, metric="I1", source="Registry")
    node("I1", "Metric", formula="sum(energy_kWh)/sum(output_kg)", source="Registry")
    for name, meaning in zip(style.names, (v.BOTH, v.ONLY), strict=True):
        node(name, "Rule", includes=meaning, source="Registry")
    for n in data.notices:
        node(n.id, "Notice", scope=n.scope, start=n.start, end=n.end, rule=rule[n.rule], source="Registry")
    return triples


def linked(data: Evidence, style: Display, edges: bool) -> list[str]:
    text = [v.DICTIONARY, v.relationships(data.meters, False), v.CATALOG, v.ONTOLOGY, v.EDGE if edges else v.GRAPH]
    triples = graph(data, style)
    if edges:
        return text + [" ".join(t) for t in triples]
    nodes = {}
    for subject, predicate, obj in triples:
        nodes.setdefault(subject, []).append(f"{predicate} {obj}")
    return text + [subject + " -> " + " | ".join(values) for subject, values in nodes.items()]


def render(data: Evidence, view: str, style: Display) -> str:
    if view in ("L5", "EDGE"):
        body = linked(data, style, view == "EDGE")
    elif view in ("L0", "L1", "L2", "L3", "L4"):
        body = tables(data, int(view[-1]), style)
    else:
        raise ValueError("unrecognised representation")
    labels = [ABSTAIN if c == "I" else c for c in style.order]
    return "\n".join([v.QUESTION.format(direction="lower" if style.lower else "higher"), v.CONTRACT,
                       v.STEPS if style.steps else v.GOAL, *body, v.OPTIONS.format(", ".join(labels))])
