"""Evaluator-only generation and exact checks of a dated two-meter join."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from fractions import Fraction
from random import Random

from ..reference import ABSTAIN, ALL, EXCLUDE, Run, Site, expected_action, verified_reference

SEED = 32021
ORDERS = ("ABI", "AIB", "IAB", "BAI", "BIA", "IBA")
EXTRA = {4, 6, 7, 9, 15, 16, 18, 21}
FLIP = {"A": "B", "B": "A", ABSTAIN: ABSTAIN}
Rows = tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class Facts:
    assignments: Rows  # assignment ID, meter, line, first day, exclusive end day
    runs: Rows         # run ID, day, status, kg
    readings: Rows     # run ID, meter, kWh
    rule: str | None


@dataclass(frozen=True)
class Case:
    slot: int
    stratum: str
    band: str
    order: str
    hidden_order: str
    main: Facts
    hidden: Facts


def reverse_lines(data: Facts) -> Facts:
    return replace(data, assignments=tuple((a, m, FLIP[line], lo, hi)
                                           for a, m, line, lo, hi in data.assignments))


def evidence_order(data: Facts) -> Facts:
    return replace(data, assignments=data.assignments[2:] + data.assignments[:2])


def orient(data: Facts, swap: bool, first: str) -> Facts:
    view = reverse_lines(data) if swap else data
    return view if view.assignments[0][2] == first else evidence_order(view)


def join(data: Facts, *, fixed: bool = False) -> tuple[Run, ...]:
    readings = {r: (m, int(v)) for r, m, v in data.readings}
    if (len(readings) != len(data.readings) or len(readings) != len(data.runs)
            or set(readings) != {r[0] for r in data.runs}):
        raise ValueError("run and meter keys must match one to one")
    rows = []
    for rid, day, kind, kg in data.runs:
        meter, kwh = readings[rid]
        when = 1 if fixed else int(day)
        [line] = [line for _, m, line, lo, hi in data.assignments
                  if m == meter and int(lo) <= when < int(hi)]
        rows.append(Run(line, {"normal": "N", "changeover": "C"}[kind], int(kg), kwh))
    return tuple(rows)


def sql_totals(data: Facts) -> dict:
    """Independent relational join from three displayed tables, with no Python filtering."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE a(id TEXT PRIMARY KEY,m TEXT,line TEXT,lo INTEGER,hi INTEGER);
            CREATE TABLE r(id TEXT PRIMARY KEY,day INTEGER,kind TEXT,kg INTEGER);
            CREATE TABLE e(id TEXT PRIMARY KEY,m TEXT,kwh INTEGER);
        """)
        for table, records in zip("are", (data.assignments, data.runs, data.readings)):
            marks = ",".join("?" * len(records[0]))
            db.executemany(f"INSERT INTO {table} VALUES ({marks})", records)
        rows = db.execute("""
            WITH rules(rule) AS (VALUES ('exclude'), ('all'))
            SELECT rule,line,sum(kg),sum(kwh)
            FROM r JOIN e ON r.id=e.id JOIN a ON a.m=e.m AND day>=lo AND day<hi
            CROSS JOIN rules WHERE rule='all' OR kind='normal' GROUP BY rule,line
        """)
        return {(policy, line): (kg, kwh) for policy, line, kg, kwh in rows}


def verify(data: Facts) -> str:
    results = verified_reference(Site(join(data), data.rule or ALL))
    sql = sql_totals(data)
    for rule, result in results.items():
        if sql[rule, "A"] + sql[rule, "B"] != result[:4]:
            raise ValueError("SQL and integer reference totals disagree")
    return expected_action(results, data.rule)


def candidate(rng: Random) -> Facts:
    """Generate without a policy, target letter, prompt order or treatment assignment."""
    meters = rng.sample(range(11, 99), 2)
    cut = rng.randint(12, 19)
    ids = rng.sample(range(101, 999), 4)
    assignments = []
    for i, line in enumerate("AB"):
        for j, (lo, hi) in enumerate(((1, cut), (cut, 32))):
            assignments.append((str(ids.pop()), str(meters[i ^ j]), line, str(lo), str(hi)))
    runs, readings = [], []
    ids = rng.sample(range(101, 999), 6)
    for i in range(2):
        days = [rng.randint(1, cut - 1), rng.randint(cut, 31), rng.randint(1, 31)]
        for day, kind in zip(days, ("normal", "normal", "changeover")):
            rid = str(ids.pop())
            runs.append((rid, str(day), kind, str(rng.randint(10, 89))))
            readings.append((rid, str(meters[i ^ (day >= cut)]), str(rng.randint(10, 89))))
    rng.shuffle(runs)
    rng.shuffle(readings)
    return Facts(tuple(assignments), tuple(runs), tuple(readings), None)


def totals(runs: tuple[Run, ...], rule: str) -> dict:
    result = {}
    for line in "AB":
        rows = [r for r in runs if r.line == line and (rule == ALL or r.kind == "N")]
        result[line] = (sum(r.kg for r in rows), sum(r.kwh for r in rows))
    return result


def intensities(runs: tuple[Run, ...], rule: str) -> dict:
    return {line: Fraction(kwh, kg) for line, (kg, kwh) in totals(runs, rule).items()}


def generate(number: int, stratum: str, band: str) -> Facts:
    rng = Random(f"{SEED}/events/{number}")
    for _ in range(10000):
        data = candidate(rng)
        runs = join(data)
        worlds = [intensities(runs, rule) for rule in (ALL, EXCLUDE)]
        stable = len({max(v, key=v.get) for v in worlds}) == 1
        gap = min(abs(v["A"] - v["B"]) / max(v.values()) for v in worlds)
        if stable != (stratum == "stable") or not Fraction(1, 10) <= gap < Fraction(3, 5):
            continue
        if (gap < Fraction(1, 4)) == (band == "near"):
            return data
    raise RuntimeError("no eligible site")


def cases() -> list[Case]:
    # The eight presentation diagnostics span the full stratum x rule x gap grid.
    # Assign the two remaining copies of that grid to the other sixteen slots.
    rng = Random(SEED)
    grid = [(s, r, b) for s in ("stable", "reversal") for r in (ALL, EXCLUDE)
            for b in ("near", "far")]
    slots = [(n, o, winner, first) for n, (o, (winner, first)) in enumerate(
        ((o, p) for o in ORDERS for p in ("AA", "BB", "AB", "BA")), 1)]
    groups = {True: grid.copy(), False: grid * 2}
    for values in groups.values():
        rng.shuffle(values)
    # Hidden presentations have an independent draw of orientation and order
    # within stratum. They never depend on which private policy was assigned.
    hidden = {}
    for s in ("stable", "reversal"):
        assignments = [(o, letter) for o in ORDERS for letter in "AB"]
        rows = list("AB" * 6)
        local = Random(f"{SEED}/hidden/{s}")
        local.shuffle(assignments)
        local.shuffle(rows)
        hidden[s] = list(zip(assignments, rows))
    result = []
    for slot, order, target, first in slots:
        s, rule, band = groups[slot in EXTRA].pop()
        raw = generate(slot, s, band)
        base = replace(raw, rule=rule)
        main = orient(base, verify(base) != target, first)
        (horder, label), head = hidden[s].pop()
        # Stable targets balance A/B, reversal labels have no privileged winner.
        swap = verify(raw) != label if s == "stable" else label == "A"
        blind = orient(raw, swap, head)
        if verify(main) != target or (verify(blind) == ABSTAIN) != (s == "reversal"):
            raise ValueError("site assignment mismatch")
        result.append(Case(slot, s, band, order, horder, main, blind))
    return result
