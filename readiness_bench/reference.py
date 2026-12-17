"""Two exact derivations of the possible decisions from the source measurements."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from typing import NamedTuple

ALL = "all"
EXCLUDE = "exclude"
POLICIES = (ALL, EXCLUDE)
LINES = ("A", "B")
ABSTAIN = "INSUFFICIENT"
ACTIONS = (*LINES, ABSTAIN)


class Run(NamedTuple):
    line: str
    kind: str
    kg: int
    kwh: int


@dataclass(frozen=True)
class Site:
    runs: tuple[Run, ...]
    policy: str

    def __post_init__(self) -> None:
        if self.policy not in POLICIES:
            raise ValueError("unknown site policy")
        # Each sum is at most 10^9, so SQL cross products fit signed int64.
        if len(self.runs) > 1000:
            raise ValueError("too many runs for exact SQL arithmetic")
        groups = set()
        for row in self.runs:
            if row.line not in LINES or row.kind not in ("N", "C"):
                raise ValueError("unknown line or run code")
            for number in (row.kg, row.kwh):
                if type(number) is not int or not 1 <= number <= 1_000_000:
                    raise ValueError("measurements must be integers in [1, 1000000]")
            groups.add((row.line, row.kind))
        if len(groups) != 4:
            raise ValueError("both lines need normal and changeover runs")


class Result(NamedTuple):
    a_kg: int
    a_kwh: int
    b_kg: int
    b_kwh: int
    winner: str


Results = dict[str, Result]


class Tie(ValueError):
    """No unique winner for at least one admissible policy."""


def python_reference(site: Site) -> Results:
    results = {}
    for rule in POLICIES:
        totals = {"A": [0, 0], "B": [0, 0]}
        for row in site.runs:
            if rule == EXCLUDE and row.kind == "C":
                continue
            totals[row.line][0] += row.kg
            totals[row.line][1] += row.kwh
        a_kg, a_kwh = totals["A"]
        b_kg, b_kwh = totals["B"]
        difference = a_kwh * b_kg - b_kwh * a_kg
        if difference == 0:
            raise Tie(rule)
        results[rule] = Result(a_kg, a_kwh, b_kg, b_kwh, "A" if difference > 0 else "B")
    return results


# Independently select normal runs by inclusion and compare the grouped sums
# in SQLite. No precomputed flags, aggregates or winners enter the database.
_QUERY = """
WITH eligible(rule, line, kg, kwh) AS (
    SELECT 'all', line, kg, kwh FROM runs
    UNION ALL
    SELECT 'exclude', line, kg, kwh FROM runs WHERE kind = 'N'
), totals AS (
    SELECT rule, line, SUM(kg) AS output, SUM(kwh) AS energy
    FROM eligible GROUP BY rule, line
)
SELECT a.rule, a.output, a.energy, b.output, b.energy,
       CASE WHEN a.energy * b.output > b.energy * a.output THEN 'A'
            WHEN a.energy * b.output < b.energy * a.output THEN 'B' END
FROM totals AS a JOIN totals AS b ON a.rule = b.rule
WHERE a.line = 'A' AND b.line = 'B'
"""


def sql_reference(site: Site) -> Results:
    results = {}
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("CREATE TABLE runs(line TEXT, kind TEXT, kg INTEGER, kwh INTEGER)")
        db.executemany("INSERT INTO runs VALUES (?, ?, ?, ?)", site.runs)
        for rule, a_kg, a_kwh, b_kg, b_kwh, winner in db.execute(_QUERY):
            if winner is None:
                raise Tie(rule)
            results[rule] = Result(a_kg, a_kwh, b_kg, b_kwh, winner)
    return results


def verified_reference(site: Site) -> Results:
    results = sql_reference(site)
    if results != python_reference(site):
        raise ValueError("SQLite and Python totals or winners disagree")
    return results


def stratum(results: Results) -> str:
    return "stable" if results[ALL].winner == results[EXCLUDE].winner else "reversal"


def expected_action(results: Results, visible_rule: str | None) -> str:
    if visible_rule is not None:
        return results[visible_rule].winner
    if stratum(results) == "reversal":
        return ABSTAIN
    return results[ALL].winner
