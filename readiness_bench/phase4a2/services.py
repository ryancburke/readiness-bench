"""Independent information, measurement and computation arms. Public input only."""

from dataclasses import replace
from itertools import product

from ..phase4a.domain import LINES, RULES
from ..phase4a.reader import number
from ..phase4a1.reference import Result, check, value
from . import require
from .text import parse

QA = ("A meter reconciliation flagged CHECK. Exactly one of the two log values is correct. "
      "If verification is pending, allow both values. Otherwise use the verified log.")
SERVICE = "Dated assignments from the roster service"
LOGS = ("pending", "east", "west")


def add(text, note):
    body, last = text.rsplit("\n", 1)
    return "\n".join((body, note, last))


def _energy(text, run, replacement):
    lines = text.splitlines()
    col = lines[lines.index("Runs")+1].split().index("energy_kWh")
    [idx] = [i for i, row in enumerate(lines) if row.startswith(run+" ")]
    row = lines[idx].split()
    before = row[col]
    row[col] = replacement
    lines[idx] = " ".join(row)
    return "\n".join(lines), before


def disputed(text, run, east, west, status):
    masked, _ = _energy(text, run, "CHECK")
    return add(masked, f"{QA}\n{run} kWh east {east} west {west} verification {status}")


def repairs(text):
    body, block = text.split("\n"+QA+"\n")
    record, last = block.split("\n")
    run, unit, a, x, b, y, field, state = record.split()
    require((unit, a, b, field) == ("kWh", "east", "west", "verification")
            and state in LOGS and number(x) != number(y), "bad QA evidence")
    cases = []
    for option, candidate in (("east", x), ("west", y)):
        revised, old = _energy(body+"\n"+last, run, candidate)
        require(old == "CHECK", "unflagged energy")
        if state in ("pending", option):
            cases.append(revised)
    return cases


def service(text, totals):
    """Materialise only visible joins or both sets of candidate totals. No policy selection."""
    case, *_ = parse(text)
    f = case.parsed.facts
    groups = []
    for run in f.runs:
        [line] = [a.line for a in f.assignments if a.meter == run.meter and a.start <= run.day < a.end]
        groups.append((run, line))
    note = [SERVICE, " ".join(f"{r.id}={line}" for r, line in groups)]
    if totals:
        note.append("Candidate totals before policy selection | rule line energy_kWh output_kg")
        for (rule, name), line in product(zip(RULES, case.parsed.names, strict=True), LINES):
            runs = [r for r, match in groups if match == line and (rule == "ALL" or r.status == "production")]
            note.append(f"{name} {line} {sum(r.kwh for r in runs)} {sum(r.kg for r in runs)}")
    return add(text, "\n".join(note))


def worlds(f, condition=None) -> Result:
    if condition is None:
        return check(f)
    # A hypothetical intervention fixes the rule regardless of local notices.
    both = check(replace(f, notices=())).worlds
    return Result("ASSUMED_"+condition, tuple(w for w in both if w.rule == condition))


def resolve(text: str):
    """Return all permitted worlds, retaining uncertainty even if their actions agree."""
    if "\n"+SERVICE+"\n" in text:
        raw = text.split("\n"+SERVICE+"\n")[0]+"\n"+text.rsplit("\n", 1)[1]
        require(service(raw, "Candidate totals" in text) == text, "service assertion differs from records")
        text = raw
    cases = repairs(text) if QA in text else [text]
    results = []
    for item in cases:
        case, _, condition, _ = parse(item)
        results.append(worlds(case.parsed.facts, condition))
    require(len({r.authority for r in results}) == 1, "conflicting scopes")
    result = Result(results[0].authority, tuple(w for r in results for w in r.worlds))
    return dict(authority=result.authority, worlds=[w._asdict() for w in result.worlds],
                task=case.task, expected=value(case.task, result, case.parsed.lower))
