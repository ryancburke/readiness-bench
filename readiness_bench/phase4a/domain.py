"""Finite evidence contract for a single synthetic reporting period."""

from dataclasses import dataclass
from typing import NamedTuple

ALL, NORMAL = "ALL", "NORMAL"
RULES = (ALL, NORMAL)
LINES = ("A", "B")
GROUPS = ("G1", "G2")
ABSTAIN = "INSUFFICIENT"
FLIP = {"A": "B", "B": "A", ABSTAIN: ABSTAIN}


class Run(NamedTuple):
    id: str
    meter: str
    day: int
    status: str
    kg: int
    kwh: int


class Assignment(NamedTuple):
    id: str
    meter: str
    line: str
    start: int
    end: int


class Notice(NamedTuple):
    id: str
    scope: str
    start: int
    end: int
    rule: str


@dataclass(frozen=True)
class Evidence:
    runs: tuple[Run, ...]
    assignments: tuple[Assignment, ...]
    parent: str
    notices: tuple[Notice, ...]
    report: int = 20

    report_days = (20,)
    window_counts = (2,)
    meter_sets = (("M7", "M8"),)

    @property
    def meters(self) -> tuple[str, ...]:
        return self.meter_sets[0]

    def validate(self) -> None:
        """Reject damaged inputs. Unresolved policy is a legitimate evidence state."""
        def positive(n):
            return type(n) is int and 0 < n <= 10000

        if self.parent not in GROUPS or self.report not in self.report_days or type(self.report) is not int:
            raise ValueError("invalid scope or report day")
        if not (1 <= len(self.runs) <= 12 and self.meters in self.meter_sets and len(self.notices) <= 12):
            raise ValueError("unsupported record count")
        for rows, prefix in ((self.runs, "R"), (self.assignments, "T"), (self.notices, "N")):
            ids = [row.id for row in rows]
            if len(set(ids)) != len(ids) or any(
                    not (i.startswith(prefix) and i[1:].isascii() and i[1:].isdigit()) for i in ids):
                raise ValueError("duplicate or invalid record identity")
        for r in self.runs:
            if (r.meter not in self.meters or r.status not in ("production", "changeover")
                    or not positive(r.day) or r.day > self.report or not positive(r.kg) or not positive(r.kwh)):
                raise ValueError("invalid observation")
        for a in self.assignments:
            if (a.meter not in self.meters or a.line not in LINES
                    or not positive(a.start) or not positive(a.end) or not a.start < a.end <= 21):
                raise ValueError("invalid assignment")
        for meter in self.meters:
            periods = sorted((a.start, a.end) for a in self.assignments if a.meter == meter)
            if (len(periods) not in self.window_counts or periods[0][0] != 1 or periods[-1][1] != 21
                    or any(left[1] != right[0] for left, right in zip(periods, periods[1:]))):
                raise ValueError("overlapping or incomplete meter coverage")
        for n in self.notices:
            if (n.scope not in ("P1", *GROUPS) or n.rule not in RULES or
                    not positive(n.start) or not positive(n.end) or n.start >= n.end):
                raise ValueError("invalid notice")


class World(NamedTuple):
    rule: str
    a_kg: int
    a_kwh: int
    b_kg: int
    b_kwh: int
    choice: str


class Decision(NamedTuple):
    worlds: tuple[World, ...]
    answer: str
