"""Visible grammar. The recorded phase 4A grammar is left unchanged."""

from dataclasses import dataclass

from ..phase4a import vocabulary as v
from ..phase4a.domain import Evidence
from ..phase4a.reader import NAMES, Parsed, read
from ..phase4a.render import Display, render

AUTHORITY = ("PLANT_ALL", "PLANT_NORMAL", "GROUP_ALL", "GROUP_NORMAL",
             "PLANT_CONFLICT", "GROUP_CONFLICT", "MISSING")
PROBES = {
    "authority": (
        "Which authority and inclusion rule govern the reporting period? ALL means both statuses "
        "and NORMAL means production only. Use CONFLICT at the highest applicable scope if rules "
        "disagree, or MISSING for no applicable notice.",
        "Return exactly one label from " + ", ".join(AUTHORITY) + "."),
    "metric": (
        "Under the governing rule, report eligible totals and energy intensity for each line. "
        "Use sums, then convert kWh/kg to Wh/kg and round each rate to the nearest whole Wh/kg "
        "(half rounds up). With no eligible readings on a line use zero totals and null for its rate.",
        "Return only a JSON array [A_kWh, A_kg, B_kWh, B_kg, A_Wh_per_kg, B_Wh_per_kg] "
        "with integer entries or null for undefined rates."),
    "threshold": (
        "Compare each line's exact eligible total kWh divided by eligible total kg to 1 kWh/kg. "
        "Then identify the line with greater intensity, using unrounded values. "
        "With no eligible readings, that line's rate and the comparison between lines are undefined.",
        "Return exactly three space-separated labels. For A then B use BELOW, EQUAL, ABOVE or UNDEFINED. "
        "For the higher line use A, B, TIE or UNDEFINED."),
}


@dataclass(frozen=True)
class Case:
    task: str
    parsed: Parsed
    reversed_rules: bool
    notices_first: bool


def reverse_note(note: str) -> str:
    first, second, rest = note.split(". ", 2)
    return ". ".join((second, first, rest))


NOTES = {v.POLICY.format(all=a, normal=n) for a, n in NAMES}
BACK = {reverse_note(note): note for note in NOTES}


def exchange(lines: list[str], view: str) -> None:
    if view in ("L0", "L1", "L2", "L3"):
        i = lines.index(v.LINEAGE) + 1
        lines[i] = reverse_note(lines[i])
        return
    if view == "L4":
        start = lines.index(v.RULE_HEADER)+1
        width = 1
    else:
        start = next(i for i, line in enumerate(lines) if " type Rule" in line)
        width = 3 if view == "EDGE" else 1
    mid, end = start+width, start+2*width
    lines[start:end] = lines[mid:end] + lines[start:mid]


def prompt(data: Evidence, view: str, display: Display, reverse: bool, task="action", *, notices_first=False) -> str:
    """No keys, site, generator information, files or response history."""
    lines = render(data, view, display).split("\n")
    if reverse:
        exchange(lines, view)
    if notices_first:
        if view in ("L5", "EDGE"):
            start = lines.index(v.GRAPH if view == "L5" else v.EDGE)+1
            notices = next(i for i, line in enumerate(lines) if " type Notice" in line)
        else:
            start, notices = lines.index("Runs"), lines.index("Notices")
        lines[start:-1] = lines[notices:-1] + lines[start:notices]
    if task != "action":
        if task not in PROBES or display.lower or display.steps:
            raise ValueError("invalid diagnostic task or display")
        question, answer = PROBES[task]
        lines = [question, *lines[3:-1], answer]
    return "\n".join(lines)


def decode(text: str, *, evidence_type: type[Evidence] = Evidence) -> Case:
    """Decode the visible definition order separately from its meaning."""
    lines = text.split("\n")
    task = "action"
    for name, (question, answer) in PROBES.items():
        if lines[0] == question:
            if lines[-1] != answer:
                raise ValueError("invalid diagnostic contract")
            task = name
            # Reuse the frozen reader for the shared evidence body only.
            lines = [v.QUESTION.format(direction="higher"), v.CONTRACT, v.GOAL,
                     *lines[1:-1], v.OPTIONS.format("A, B, INSUFFICIENT")]
            break
    first = False
    if "Notices" in lines and "Runs" in lines:
        notices, runs = lines.index("Notices"), lines.index("Runs")
        if notices < runs:
            first = True
            lines[notices:-1] = lines[runs:-1] + lines[notices:runs]
    if v.LINEAGE in lines:
        idx = lines.index(v.LINEAGE)+1
        if idx >= len(lines):
            raise ValueError("missing rule definitions")
        reverse = lines[idx] in BACK
        if reverse:
            lines[idx] = BACK[lines[idx]]
        parsed = read("\n".join(lines), evidence_type=evidence_type)
    else:
        parsed = read("\n".join(lines), evidence_type=evidence_type)
        if v.RULE_HEADER in lines:
            name = lines[lines.index(v.RULE_HEADER)+1].split()[0]
        else:
            name = next(line.split()[0] for line in lines if " type Rule" in line)
            first = parsed.triples[0][2] == "Notice"
        reverse = name == parsed.names[1]
    return Case(task, parsed, reverse, first)
