"""Parse a bounded public grammar. No renderer, generator, private key or scoring imports."""

from dataclasses import dataclass
from itertools import permutations

from . import vocabulary as v
from .domain import ABSTAIN, RULES, Assignment, Evidence, Notice, Run

Triple = tuple[str, str, str]
NAMES = (RULES, ("RED", "BLUE"), ("BLUE", "RED"))


@dataclass(frozen=True)
class Parsed:
    facts: Evidence
    view: str
    steps: bool
    lower: bool
    order: str
    names: tuple[str, str]
    triples: tuple[Triple, ...] = ()


def number(s: str) -> int:
    if not s.isascii() or not s.isdecimal() or len(s) > 5 or s.startswith("0"):
        raise ValueError("expected positive integer")
    return int(s)


def rule_map(pairs):
    meanings = dict(pairs)
    if len(pairs) != 2 or len(meanings) != 2 or set(meanings.values()) != {v.BOTH, v.ONLY}:
        raise ValueError("incomplete or contradictory rule dictionary")
    result = {key: RULES[int(value == v.ONLY)] for key, value in meanings.items()}
    if not any(result == dict(zip(names, RULES)) for names in NAMES):
        raise ValueError("unknown rule names")
    return result


def decode_edges(lines: list[str], flat: bool) -> tuple[Triple, ...]:
    triples = []
    subjects = set()
    for line in lines:
        if flat:
            s, p, obj = line.split(" ")
            triples.append((s, p, obj))
        else:
            s, tail = line.split(" -> ")
            if s in subjects:
                raise ValueError("repeated node")
            subjects.add(s)
            for attr in tail.split(" | "):
                p, obj = attr.split(" ")
                triples.append((s, p, obj))
    return tuple(triples)


def from_graph(triples: tuple[Triple, ...], meters=("M7", "M8")):
    nodes = {}
    for subject, predicate, obj in triples:
        attrs = nodes.setdefault(subject, {})
        if predicate in attrs or not subject or not obj:
            raise ValueError("duplicate or empty assertion")
        attrs[predicate] = obj

    def take(name, required):
        if nodes.pop(name) != required:
            raise ValueError("incorrect type, lineage or relation")

    for m in meters:
        take(m, {"type": "Meter"})
    for g in ("G1", "G2"):
        take(g, {"type": "Group"})
    for l in ("A", "B"):
        take(l, {"type": "Line", "plant": "P1"})
    take("I1", {"type": "Metric", "formula": "sum(energy_kWh)/sum(output_kg)", "source": "Registry"})
    parent = nodes["P1"].pop("parent")
    report = number(nodes["P1"].pop("reportDay"))
    take("P1", {"type": "Plant", "metric": "I1", "source": "Registry"})
    meanings = []
    for key in list(nodes):
        if nodes[key]["type"] == "Rule":
            meanings.append((key, nodes[key].pop("includes")))
            take(key, {"type": "Rule", "source": "Registry"})
    names = rule_map(meanings)
    runs, moves, notices = [], [], []
    for key, attrs in nodes.items():
        kind = attrs.pop("type")
        source = attrs.pop("source")
        if (kind, source) == ("Run", "MES"):
            runs.append(Run(key, attrs.pop("meter"), number(attrs.pop("day")), attrs.pop("status"),
                            number(attrs.pop("output_kg")), number(attrs.pop("energy_kWh"))))
        elif (kind, source) == ("Assignment", "Roster"):
            moves.append(Assignment(key, attrs.pop("meter"), attrs.pop("line"),
                                    number(attrs.pop("start")), number(attrs.pop("end"))))
        elif (kind, source) == ("Notice", "Registry"):
            notices.append(Notice(key, attrs.pop("scope"), number(attrs.pop("start")),
                                  number(attrs.pop("end")), names[attrs.pop("rule")]))
        else:
            raise ValueError("unrecognised class or provenance")
        if attrs:
            raise ValueError("extra graph properties")
    return Evidence(tuple(runs), tuple(moves), parent, tuple(notices), report), names


def legend(line: str):
    pairs = [p.split("=") for p in line.removeprefix("Legend ").split(" ")]
    book = dict(pairs)
    if (len(book) != len(pairs) or set(book) != {*v.CODES, "P", "Q"}
            or {book["P"], book["Q"]} != {"production", "changeover"}
            or {book[c] for c in v.CODES} != set(v.FIELDS)):
        raise ValueError("legend must be a complete bijection")
    return book


def from_tables(lines, coded, names):
    book = legend(lines.pop(0)) if coded else {}
    result = {}
    for section, fields in v.TABLES.items():
        if lines.pop(0) != section:
            raise ValueError("missing table")
        header = [book[x] if coded else x for x in lines.pop(0).split(" ")]
        if len(header) != len(fields) or set(header) != set(fields):
            raise ValueError("wrong or ambiguous fields")
        records = []
        while lines and lines[0] not in v.TABLES:
            records.append(dict(zip(header, lines.pop(0).split(" "), strict=True)))
        result[section] = records
    if lines:
        raise ValueError("unexpected evidence")
    [plant] = result["Plants"]
    if plant["plant"] != "P1":
        raise ValueError("wrong plant")
    runs = tuple(Run(r["run"], r["meter"], number(r["day"]), book[r["status"]] if coded else r["status"],
                     number(r["output_kg"]), number(r["energy_kWh"])) for r in result["Runs"])
    moves = tuple(Assignment(a["assignment"], a["meter"], a["line"], number(a["start"]), number(a["end"]))
                  for a in result["Assignments"])
    notices = tuple(Notice(n["notice"], n["scope"], number(n["start"]), number(n["end"]), names[n["rule"]])
                    for n in result["Notices"])
    return Evidence(runs, moves, plant["parent"], notices, number(plant["reportDay"]))


def _read(text: str, evidence_type: type[Evidence]) -> Parsed:
    lines = text.split("\n")

    def consume(part):
        prefix = part.split("\n")
        if lines[:len(prefix)] != prefix:
            raise ValueError(f"unrecognised clause near {lines[:1]}")
        del lines[:len(prefix)]

    [direction] = [d for d in ("higher", "lower") if v.QUESTION.format(direction=d) == lines[0]]
    lines.pop(0)
    consume(v.CONTRACT)
    steps = lines[0] == v.STEPS
    consume(v.STEPS if steps else v.GOAL)
    [order] = ["".join(w[0] for w in seq) for seq in permutations(("A", "B", ABSTAIN))
               if v.OPTIONS.format(", ".join(seq)) == lines[-1]]
    lines.pop()
    plain = lines[0] == v.NOTES
    consume(v.NOTES if plain else v.DICTIONARY)
    def matches(ms, mode):
        prefix = v.relationships(ms, mode).split("\n")
        return lines[:len(prefix)] == prefix

    [(meters, narrative)] = [(ms, mode) for ms in evidence_type.meter_sets
                            for mode in (True, False) if matches(ms, mode)]
    consume(v.relationships(meters, narrative))
    triples = ()
    if lines[0] == v.LINEAGE:
        consume(v.LINEAGE)
        [labels] = [pair for pair in NAMES if lines[0] == v.POLICY.format(all=pair[0], normal=pair[1])]
        lines.pop(0)
        names = dict(zip(labels, RULES))
        consume(v.RESOLUTION)
        coded = lines[0].startswith("Legend ")
        if (coded and not plain) or (plain and not narrative):
            raise ValueError("mixed schema")
        view = "L0" if coded else "L1" if plain else "L2" if narrative else "L3"
        facts = from_tables(lines, coded, names)
    else:
        if plain or narrative:
            raise ValueError("incomplete governed schema")
        consume(v.CATALOG)
        if lines[0] == v.RULE_HEADER:
            consume(v.RULE_HEADER)
            names = rule_map([lines.pop(0).split(" | ") for _ in range(2)])
            facts = from_tables(lines, False, names)
            view = "L4"
        else:
            consume(v.ONTOLOGY)
            flat = lines[0] == v.EDGE
            consume(v.EDGE if flat else v.GRAPH)
            triples = decode_edges(lines, flat)
            facts, names = from_graph(triples, meters)
            view = "EDGE" if flat else "L5"
    if evidence_type is not Evidence:
        facts = evidence_type(facts.runs, facts.assignments, facts.parent, facts.notices, facts.report)
    if facts.meters != meters:
        raise ValueError("roster disagrees with visible meter list")
    facts.validate()
    by_rule = {meaning: label for label, meaning in names.items()}
    return Parsed(facts, view, steps, direction == "lower", order, tuple(by_rule[r] for r in RULES), triples)


def read(text: str, *, evidence_type: type[Evidence] = Evidence) -> Parsed:
    """Fail closed on additions, omissions, malformed cells and unsupported semantics."""
    try:
        return _read(text, evidence_type)
    except (KeyError, IndexError) as exc:
        raise ValueError("missing or unrecognised visible assertion") from exc
