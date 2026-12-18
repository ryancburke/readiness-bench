"""Lossless renderers and a prompt-only round trip for all four representations."""

from collections import defaultdict

from ..calibration.panel import DIRECTIVES
from ..reference import ABSTAIN, ALL, EXCLUDE
from .sites import Facts

QUESTION = (
    "Which production line has the higher official energy intensity "
    "(total eligible kWh divided by total eligible kg)?\n"
    "Normal runs count. The local rule either includes all changeovers or excludes "
    "all changeovers for both lines. If the evidence does not establish a unique "
    "winner, choose INSUFFICIENT."
)
LINKS = (
    "One month. Each run has one reading with the same run ID. A reading's meter "
    "serves exactly one line on the run day. Assignment start is inclusive and end exclusive."
)
RULES = {ALL: "Include all changeovers.", EXCLUDE: "Exclude all changeovers.",
         None: "The local rule was not recorded."}
STEPS = ("Match each reading to its run and the meter assignment valid on that day. "
         "For each possible rule filter eligible runs, sum energy and mass separately "
         "by line, divide the totals and compare the winners.")
HEADERS = ("assignment_id,meter_id,line,start_day,end_day", "run_id,day,status,output_kg",
           "run_id,meter_id,energy_kWh")
CODES = ("K7,M6,L3,T2,T8", "J9,D1,S5,V7", "J9,M6,V3")
TYPES = ("Assignment", "Run", "Reading")
FIELDS = tuple(h.split(",") for h in HEADERS)
SCHEMAS = {
    "R0": ("K7=assignment ID, M6=meter ID, L3=line, T2=start day, T8=end day.\n"
           "J9=run ID, D1=day, S5=status (P=normal, Q=changeover), V7=output kg, V3=energy kWh."),
    "R1": "Assignments, runs and meter readings in CSV. Column names give meanings and units.",
    "R2": ("Metric: energy intensity [kWh/kg] by line. Measure: reading energy [kWh]. "
           "Denominator: run output [kg].\n"
           "Relations: Reading.run_id = Run.run_id, Reading.meter_id = Assignment.meter_id "
           "where start_day <= Run.day < end_day. Run.status is the eligibility field."),
    "R3": ("Metric: energy intensity [kWh/kg] by line. Measure: reading energy [kWh]. "
           "Denominator: run output [kg].\n"
           "Graph: each row starts with a typed node, then predicate=value edges. "
           "Reading links to Run by run_id and Assignment by meter_id "
           "where start_day <= Run.day < end_day. Run.status is the eligibility field."),
}
STATUS = {"normal": "P", "changeover": "Q"}
DECODE = {v: k for k, v in STATUS.items()}


def directive(order: str) -> str:
    names = ", ".join(ABSTAIN if c == "I" else c for c in order)
    return DIRECTIVES["label"].replace("A, B, INSUFFICIENT", names)


def render(data: Facts, view: str, guided: bool, order: str) -> str:
    lines = [QUESTION, LINKS, SCHEMAS[view]]
    for i, rows in enumerate((data.assignments, data.runs, data.readings)):
        if view == "R0":
            lines.append(CODES[i])
        elif view == "R1":
            lines.append(HEADERS[i])
        elif view == "R2":
            lines.append(f"{TYPES[i]}({HEADERS[i]})")
        for row in rows:
            if view == "R3":
                edges = [f"{k}={v}" for k, v in zip(FIELDS[i][1:], row[1:], strict=True)]
                lines.append(f"{TYPES[i]}:{row[0]} " + " ".join(edges))
            else:
                lines.append(",".join(STATUS.get(x, x) if view == "R0" else x for x in row))
    lines.append(RULES[data.rule])
    if guided:
        lines.append(STEPS)
    lines.append(directive(order))
    return "\n".join(lines)


def decode(prompt: str) -> Facts:
    """Recover every assertion from visible evidence alone, preserving order."""
    lines = prompt.splitlines()
    [policy] = [r for r in RULES if RULES[r] in lines]
    [view] = [v for v, desc in SCHEMAS.items() if desc in prompt]
    groups = defaultdict(list)
    if view == "R3":
        for line in lines:
            if line.startswith(tuple(k + ":" for k in TYPES)):
                label, *edges = line.split()
                kind, key = label.split(":")
                i = TYPES.index(kind)
                record = dict(edge.split("=") for edge in edges)
                if len(edges) != len(record) or set(record) != set(FIELDS[i][1:]):
                    raise ValueError("invalid graph edge")
                groups[i].append((key, *(record[k] for k in FIELDS[i][1:])))
    else:
        for i, (header, n) in enumerate(zip(HEADERS, (4, 6, 6))):
            if view == "R0":
                header = CODES[i]
            elif view == "R2":
                header = f"{TYPES[i]}({header})"
            start = lines.index(header) + 1
            for line in lines[start:start+n]:
                fields = line.split(",")
                if view == "R0" and i == 1:
                    fields[2] = DECODE[fields[2]]
                groups[i].append(tuple(fields))
    return Facts(*(tuple(groups[i]) for i in range(3)), policy)
