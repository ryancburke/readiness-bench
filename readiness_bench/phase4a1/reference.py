"""Text-only resolution by exact arithmetic and independent SQLite queries."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache

from ..phase4a.domain import ABSTAIN, ALL, RULES, Evidence, World
from ..phase4a.evaluate import fractions, sql
from .text import Case, decode


@dataclass(frozen=True)
class Result:
    authority: str
    worlds: tuple[World, ...]


def from_records(data: Evidence) -> Result:
    data.validate()
    for scope in ("P1", data.parent):
        enabled = {n.rule for n in data.notices
                   if n.scope == scope and n.start <= data.report < n.end}
        if enabled:
            level = "PLANT" if scope == "P1" else "GROUP"
            status = level+"_"+(next(iter(enabled)) if len(enabled) == 1 else "CONFLICT")
            break
    else:
        status = "MISSING"
    worlds = []
    for rule in RULES:
        if enabled and rule not in enabled:
            continue
        totals = []
        for line in "AB":
            rows = [r for r in data.runs if (rule == ALL or r.status == "production")
                    and any(a.line == line and a.meter == r.meter and a.start <= r.day < a.end
                            for a in data.assignments)]
            totals.extend((sum(r.kg for r in rows), sum(r.kwh for r in rows)))
        a, x, b, y = totals
        if not a or not b:
            winner = "UNDEFINED"
        else:
            left, right = Fraction(x, a), Fraction(y, b)
            winner = "TIE" if left == right else "A" if left > right else "B"
        worlds.append(World(rule, a, x, b, y, winner))
    return Result(status, tuple(worlds))


# Keep evidence of conflict distinct from a missing notice. Outer joins preserve
# empty eligible sets. Products are bounded by (12 * 10,000)^2.
QUERY = """
WITH active AS (
  SELECT policy, CASE WHEN scope='P1' THEN 2 ELSE 1 END AS priority
  FROM notices WHERE starts<=:day AND ends>:day AND scope IN ('P1', :owner)
), top AS (
  SELECT DISTINCT policy, priority FROM active WHERE priority=(SELECT max(priority) FROM active)
), policies(policy) AS (VALUES ('ALL'), ('NORMAL')),
admitted AS (
  SELECT policy FROM policies WHERE policy IN (SELECT policy FROM top) OR NOT EXISTS (SELECT 1 FROM top)
), lines(line) AS (VALUES ('A'), ('B')),
rollup AS (
  SELECT p.policy, l.line, coalesce(sum(r.kg),0) AS kg, coalesce(sum(r.energy),0) AS energy
  FROM admitted p CROSS JOIN lines l
  LEFT JOIN moves m ON m.line=l.line
  LEFT JOIN runs r ON r.meter=m.meter AND r.day>=m.starts AND r.day<m.ends
       AND (p.policy='ALL' OR r.kind='production')
  GROUP BY p.policy, l.line
)
SELECT CASE (SELECT max(priority) FROM top) WHEN 2 THEN 'PLANT_' WHEN 1 THEN 'GROUP_' ELSE '' END ||
       CASE (SELECT count(*) FROM top) WHEN 0 THEN 'MISSING' WHEN 2 THEN 'CONFLICT' ELSE a.policy END,
       a.policy, a.kg, a.energy, b.kg, b.energy,
       CASE WHEN min(a.kg,b.kg)=0 THEN 'UNDEFINED'
            WHEN a.energy*b.kg=b.energy*a.kg THEN 'TIE'
            WHEN a.energy*b.kg>b.energy*a.kg THEN 'A' ELSE 'B' END
FROM rollup a JOIN rollup b ON a.policy=b.policy
WHERE a.line='A' AND b.line='B' ORDER BY a.policy
"""


def from_db(data: Evidence) -> Result:
    data.validate()
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
            CREATE TABLE runs(id PRIMARY KEY,meter,day,kind,kg,energy);
            CREATE TABLE moves(id PRIMARY KEY,meter,line,starts,ends);
            CREATE TABLE notices(id PRIMARY KEY,scope,starts,ends,policy);
        """)
        db.executemany("INSERT INTO runs VALUES (?,?,?,?,?,?)", data.runs)
        db.executemany("INSERT INTO moves VALUES (?,?,?,?,?)", data.assignments)
        db.executemany("INSERT INTO notices VALUES (?,?,?,?,?)", data.notices)
        rows = db.execute(QUERY, dict(day=data.report, owner=data.parent)).fetchall()
    [authority] = {r[0] for r in rows}
    return Result(authority, tuple(World(*r[1:]) for r in rows))


@lru_cache(maxsize=4096)
def check(data: Evidence) -> Result:
    """Cache only validated parsed facts. Different visible grammars are decoded separately."""
    result = from_records(data)
    if result != from_db(data):
        raise ValueError("inconsistent authority, totals or winners")
    if all(w.choice in ("A", "B") for w in result.worlds):
        legacy = fractions(data)
        if legacy.worlds != result.worlds or legacy != sql(data):
            raise ValueError("inconsistent with the Phase 4A evaluator")
    return result


def line_answer(worlds, lower=False):
    choices = {w.choice for w in worlds}
    if not choices or not choices <= {"A", "B"}:
        raise ValueError("tie or undefined rate outside the ranking task")
    if len(choices) > 1:
        return ABSTAIN
    line = choices.pop()
    return ("B" if line == "A" else "A") if lower else line


def per_thousand(energy: int, kg: int) -> int | None:
    if kg == 0:
        return None
    scaled = Fraction(1000*energy, kg) + Fraction(1, 2)
    return scaled.numerator // scaled.denominator


def value(task: str, result: Result, lower=False):
    if task == "action":
        return line_answer(result.worlds, lower)
    if task == "authority":
        return result.authority
    if len(result.worlds) != 1:
        raise ValueError("an absolute metric probe needs a determined policy")
    [w] = result.worlds
    if task == "metric":
        return [w.a_kwh, w.a_kg, w.b_kwh, w.b_kg, per_thousand(w.a_kwh, w.a_kg), per_thousand(w.b_kwh, w.b_kg)]
    if task == "threshold":
        def band(e, kg):
            if not kg:
                return "UNDEFINED"
            return "EQUAL" if e == kg else "ABOVE" if e > kg else "BELOW"
        return " ".join((band(w.a_kwh, w.a_kg), band(w.b_kwh, w.b_kg), w.choice))
    raise ValueError("unknown contract")


def solve(case: Case):
    return value(case.task, check(case.parsed.facts), case.parsed.lower)


def resolve(text: str, *, decoder=decode):
    case = decoder(text)
    result = check(case.parsed.facts)
    return dict(task=case.task, authority=result.authority, answer=solve(case),
                worlds=[w._asdict() for w in result.worlds])
