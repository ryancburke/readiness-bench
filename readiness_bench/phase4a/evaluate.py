"""Two deterministic evaluators. Neither accepts a site, an answer key or a view label."""

import sqlite3
from contextlib import closing
from fractions import Fraction

from .domain import ABSTAIN, ALL, LINES, RULES, Decision, Evidence, World


def fractions(facts: Evidence, lower: bool = False) -> Decision:
    facts.validate()
    options = set()
    for scope in ("P1", facts.parent):
        options = {n.rule for n in facts.notices
                   if n.scope == scope and n.start <= facts.report < n.end}
        if options:
            break
    records = {line: [] for line in LINES}
    for run in facts.runs:
        [line] = [a.line for a in facts.assignments
                  if a.meter == run.meter and a.start <= run.day < a.end]
        records[line].append(run)
    worlds = []
    for rule in RULES:
        if options and rule not in options:
            continue
        totals, rates = [], {}
        for line in LINES:
            rows = [r for r in records[line] if rule == ALL or r.status == "production"]
            kg, kwh = sum(r.kg for r in rows), sum(r.kwh for r in rows)
            if not kg:
                raise ValueError("undefined rate")
            totals.extend((kg, kwh))
            rates[line] = Fraction(kwh, kg)
        if rates["A"] == rates["B"]:
            raise ValueError("tie outside design")
        winner = (min if lower else max)(rates, key=rates.get)
        worlds.append(World(rule, *totals, winner))
    choices = {w.choice for w in worlds}
    return Decision(tuple(worlds), choices.pop() if len(choices) == 1 else ABSTAIN)


# A separate relational implementation, including precedence and ambiguity.
# Integer bounds in Evidence keep the largest cross-product below 2**63.
QUERY = """
WITH eligible AS (
  SELECT policy, CASE WHEN scope='P1' THEN 2 ELSE 1 END AS priority
  FROM notices WHERE scope IN ('P1', :parent)
    AND starts <= :report AND ends > :report
), candidates(policy) AS (VALUES ('ALL'), ('NORMAL')),
worlds AS (
  SELECT policy FROM candidates WHERE NOT EXISTS (SELECT 1 FROM eligible)
  UNION SELECT policy FROM eligible WHERE priority=(SELECT MAX(priority) FROM eligible)
), totals AS (
  SELECT w.policy, a.line, SUM(r.kg) AS kg, SUM(r.kwh) AS kwh
  FROM runs r JOIN assignments a ON r.meter=a.meter
    AND r.day>=a.starts AND r.day<a.ends CROSS JOIN worlds w
  WHERE r.status='production' OR w.policy='ALL'
  GROUP BY w.policy,a.line
)
SELECT w.policy, a.kg, a.kwh, b.kg, b.kwh,
       CASE WHEN a.kwh*b.kg=b.kwh*a.kg THEN NULL
            WHEN (a.kwh*b.kg>b.kwh*a.kg) != :lower THEN 'A' ELSE 'B' END
FROM worlds w
LEFT JOIN totals a ON a.policy=w.policy AND a.line='A'
LEFT JOIN totals b ON b.policy=w.policy AND b.line='B'
ORDER BY w.policy
"""


def sql(facts: Evidence, lower: bool = False) -> Decision:
    facts.validate()
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript("""
        CREATE TABLE runs(id PRIMARY KEY,meter,day,status,kg,kwh);
        CREATE TABLE assignments(id PRIMARY KEY,meter,line,starts,ends);
        CREATE TABLE notices(id PRIMARY KEY,scope,starts,ends,policy);
        """)
        db.executemany("INSERT INTO runs VALUES (?,?,?,?,?,?)", facts.runs)
        db.executemany("INSERT INTO assignments VALUES (?,?,?,?,?)", facts.assignments)
        db.executemany("INSERT INTO notices VALUES (?,?,?,?,?)", facts.notices)
        rows = db.execute(QUERY, dict(parent=facts.parent, report=facts.report, lower=lower)).fetchall()
    if not rows or any(None in r for r in rows):
        raise ValueError("undefined rate or tied comparison")
    worlds = tuple(World(*r) for r in rows)
    return Decision(worlds, rows[0][-1] if rows[0][-1] == rows[-1][-1] else ABSTAIN)
