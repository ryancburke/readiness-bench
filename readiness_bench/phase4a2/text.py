"""A dated plant membership replaces the direct parent in every public format."""

from dataclasses import dataclass
from itertools import groupby

from ..phase4a import vocabulary as v
from ..phase4a.domain import RULES
from ..phase4a.reader import decode_edges, number
from ..phase4a.render import Display
from ..phase4a1.text import Case, PROBES, prompt
from ..phase4a1b.config import History, decode
from . import require

ALT = ("For this reporting period, which production line has the {direction} official energy intensity "
       "(total eligible kWh divided by total eligible kg)?")
SCOPE = "Use P1's parent on reportDay for the entire period. The two dated memberships have no overlap."
NOTE = ("The Registry records memberships. Energy Office owns metric I1, revision V3, "
        "in kWh/kg at line and period grain. Registry certifies V3 from day 1 through day 20.")
GOVERNED = ("Memberships | source Registry | plant + day -> one parent\n"
            "Metric revision | metric | owner | unit | grain | start | end | authority\n"
            "V3 | I1 | EnergyOffice | kWh/kg | line-period | 1 | 21 | Registry")
VERSION = ("V3", "type", "MetricRevision")
ATTRIBUTES = (VERSION, ("V3", "metric", "I1"), ("V3", "owner", "EnergyOffice"),
              ("V3", "unit", "kWh/kg"), ("V3", "grain", "line-period"),
              ("V3", "start", "1"), ("V3", "end", "21"), ("V3", "authority", "Registry"))
HEAD = "Memberships\nrecord plant parent start end"
ONTOLOGY = v.ONTOLOGY.replace("Plant -> parent Group, reportDay", "Plant -> reportDay").replace(
    "The inverse of parent gives child plants.",
    "Membership -> plant Plant, parent Group, start, end, source\n"
    "MetricRevision -> metric Metric, owner, unit, grain, start, end, authority\n"
    "Reverse membership links to find child plants on a given day.")
CONDITIONAL = {r: f"Suppose {'both statuses count' if r == 'ALL' else 'only production counts'}, "
               "regardless of the notices. " + PROBES["metric"][0].split(", ", 1)[1].replace("report eligible", "Report eligible")
               for r in RULES}


@dataclass(frozen=True)
class Membership:
    first: str
    boundary: int
    old_first: bool

    def rows(self):
        second = "G2" if self.first == "G1" else "G1"
        return [(self.first, 1, self.boundary), (second, self.boundary, 21)][::1 if self.old_first else -1]

    def parent(self, day):
        [owner] = [g for g, start, end in self.rows() if start <= day < end]
        return owner


def history(f, boundary: int, old_first: bool) -> Membership:
    other = "G2" if f.parent == "G1" else "G1"
    return Membership(f.parent if f.report < boundary else other, boundary, old_first)


def _records(h: Membership, view: str) -> str:
    if view not in ("L5", "EDGE"):
        rows = [GOVERNED if view == "L4" else NOTE, HEAD]
        return "\n".join(rows + [f"H{i} P1 {g} {s} {e}" for i, (g, s, e) in enumerate(h.rows(), 1)])
    triples = list(ATTRIBUTES)
    for i, (g, s, e) in enumerate(h.rows(), 1):
        triples.extend((f"H{i}", k, val) for k, val in (
            ("type", "Membership"), ("plant", "P1"), ("parent", g),
            ("start", str(s)), ("end", str(e)), ("source", "Registry")))
    if view == "EDGE":
        return "\n".join(" ".join(t) for t in triples)
    return "\n".join(node+" -> "+" | ".join(p+" "+o for _, p, o in group)
                     for node, group in groupby(triples, lambda t: t[0]))


def render(f: History, h: Membership, view: str, style: Display, reverse: bool,
           alternate: bool, *, task="action", position=False) -> str:
    """No answer, factory number, counterfactual or model is available here."""
    text = prompt(f, view, style, reverse, "metric" if task in RULES else task, notices_first=position)
    if task in RULES:
        text = text.replace(PROBES["metric"][0], CONDITIONAL[task])
    if task == "action" and alternate:
        text = text.replace(v.QUESTION.format(direction="lower" if style.lower else "higher"),
                            ALT.format(direction="lower" if style.lower else "higher"))
    prefix = _records(h, view)
    if view in ("L5", "EDGE"):
        relation = "P1 parent "+f.parent+"\n" if view == "EDGE" else "parent "+f.parent+" | "
        marker = v.EDGE if view == "EDGE" else v.GRAPH
        return text.replace(relation, "").replace(v.ONTOLOGY, SCOPE+"\n"+ONTOLOGY).replace(
            marker+"\n", marker+"\n"+prefix+"\n")
    return text.replace("P1 "+f.parent+" "+str(f.report), f"P1 via_membership {f.report}").replace(
        "Plants\n", SCOPE+"\n"+prefix+"\nPlants\n")


def _parse_members(rows) -> Membership:
    (a, s, e), (b, x, y) = sorted(rows, key=lambda row: row[1])
    require({a, b} == {"G1", "G2"} and 1 == s < e == x < y == 21, "bad membership intervals")
    return Membership(a, e, rows[0][1] == 1)


def parse(text: str) -> tuple[Case, Membership, str | None, tuple]:
    """Materialise only the report-day relationship, then invoke the frozen schema reader."""
    condition = next((r for r in RULES if text.startswith(CONDITIONAL[r]+"\n")), None)
    if condition:
        text = text.replace(CONDITIONAL[condition], PROBES["metric"][0], 1)
    for direction in ("higher", "lower"):
        text = text.replace(ALT.format(direction=direction), v.QUESTION.format(direction=direction), 1)
    pre, tail = text.split(SCOPE+"\n")
    extra = ()
    if tail.startswith(ONTOLOGY+"\n"):
        tail = tail.removeprefix(ONTOLOGY+"\n")
        marker, tail = tail.split("\n", 1)
        require(marker in (v.EDGE, v.GRAPH), "unknown graph")
        flat = marker == v.EDGE
        lines = tail.splitlines()
        n = len(ATTRIBUTES)+12 if flat else 3
        extra = decode_edges(lines[:n], flat)
        require(extra[:len(ATTRIBUTES)] == ATTRIBUTES, "metric revision or owner mismatch")
        rows = []
        for i in range(2):
            start = len(ATTRIBUTES)+6*i
            attrs = {p: obj for node, p, obj in extra[start:start+6] if node == f"H{i+1}"}
            require(len(attrs) == 6 and attrs.get("type") == "Membership"
                    and attrs.get("source") == "Registry" and attrs.get("plant") == "P1", "membership node")
            rows.append((attrs["parent"], number(attrs["start"]), number(attrs["end"])))
        remainder = "\n".join(lines[n:])
        edge = "P1 reportDay " if flat else "P1 -> type Plant | reportDay "
        day = number(remainder.split(edge)[1].split()[0])
        h = _parse_members(rows)
        parent = h.parent(day)
        insert = f"P1 parent {parent}\n"+edge if flat else f"P1 -> type Plant | parent {parent} | reportDay "
        plain = pre+v.ONTOLOGY+"\n"+marker+"\n"+remainder.replace(edge, insert)
    else:
        intro, tail = tail.split("\n"+HEAD+"\n")
        first, second, plants = tail.split("\n", 2)
        rows = []
        for i, row in enumerate((first, second), 1):
            ident, plant, g, start, end = row.split()
            require((ident, plant) == (f"H{i}", "P1"), "membership identity")
            rows.append((g, number(start), number(end)))
        h = _parse_members(rows)
        day = number(plants.split("P1 via_membership ")[1].split()[0])
        plain = pre+plants.replace("P1 via_membership ", "P1 "+h.parent(day)+" ")
    case = decode(plain)
    p = case.parsed
    require(p.facts.report == day and bool(p.triples) == bool(extra), "bad report or schema")
    require(tail.startswith(_records(h, p.view)+"\n") if extra else intro == (
        GOVERNED if p.view == "L4" else NOTE), "wrong metadata")
    # Keep the raw graph facts. The intermediate direct parent is never a public edge.
    edges = extra+tuple(t for t in p.triples if t[:2] != ("P1", "parent"))
    return case, h, condition, edges
