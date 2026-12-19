"""Two public-record computations, checked against private physical tickets in panel.py."""

from contextlib import closing
from dataclasses import dataclass
from itertools import product
import sqlite3

from . import require
from .evidence import Data, NUMBERS, SCHEMA, triples


@dataclass(frozen=True)
class Computation:
    linked: dict[str, list[str]]
    paths: dict[str, list[str]]
    coverage: dict[str, str]
    net: dict[str, int]  # 1/100 pence, without rounding


def graph(data: Data, *, count_duplicates=False, skip_bridge=False) -> Computation:
    """Follow typed relations in either direction. A fixed synthetic snapshot, no retrieval."""
    nodes = {}
    for subject, field, value in triples(data):
        node = nodes.setdefault(subject, {})
        require(field not in node, "multiple properties")
        node[field] = int(value) if field in NUMBERS else value

    def find(kind, **fields):
        return [r for r in nodes.values() if r["type"] == kind and
                all(r[name] == value for name,value in fields.items())]

    plan, = find("Plan")
    day = plan["day"]

    def live(r):
        return r["start"] <= day < r["end"] and r.get("published", 0) <= day

    paths, coverage, linked, net = {}, {}, {}, {}
    register = {r["class"]:r["complete"] for r in find("Register")}
    for site in ("A","B"):
        row = nodes[site]
        require(row["type"] == "Site", "site type")
        keys = {r["class"] for r in find("Route", asset=row["primary"]) if live(r)}
        if find("Bridge") and not skip_bridge:
            keys = {b["family"] for b in find("Bridge") if b["class"] in keys and live(b)}
        paths[site] = sorted(keys)
        require(skip_bridge or keys <= register.keys(), "missing class coverage metadata")
        statuses = {c["status"] for c in find("Contract") if c["class"] in keys and live(c)}
        require(statuses <= {"active","revoked","pending"}, "unknown contract status")
        uncertain = "pending" in statuses or any(register.get(k) == "no" for k in keys)
        coverage[site] = "yes" if "active" in statuses else "unknown" if uncertain else "no"
        assets = [r["asset"] for r in find("Link", site=site) if live(r)]
        linked[site] = sorted(set(assets))
        require(row["primary"] in assets, "inactive primary asset")
        quantity = 0
        for a in assets if count_duplicates else linked[site]:
            batches = find("Batch", asset=a)
            require(batches and nodes[a]["type"] == "Asset", "asset readings")
            excess = sum(b["actual"]-nodes[a]["baseRate"]*b["mixUnits"] for b in batches)
            quantity += max(0, excess)*nodes[a]["recoveryPct"]
        rates = [r for r in find("Tariff", site=site) if live(r)]
        latest = max(t["published"] for t in rates)
        [price] = [r["pence"] for r in rates if r["published"] == latest]
        net[site] = quantity*price-10000*(row["inspection"]+row["downtime"])
    return Computation(linked, paths, coverage, net)


# Alternative path with joins on native tables, independent of graph node traversal.
QUERY = """
WITH a AS (
  SELECT b.asset, max(0, sum(b.actual) - sum(b.mixUnits)*x.baseRate) * x.recoveryPct recover
  FROM Batch b JOIN Asset x ON x.id=b.asset GROUP BY b.asset
), l AS (
  SELECT DISTINCT site,asset FROM Link WHERE start<=:d AND :d<end
), t AS (
  SELECT *, row_number() OVER (PARTITION BY site ORDER BY published DESC) seq
  FROM Tariff WHERE start<=:d AND :d<end AND published<=:d
), n AS (
  SELECT s.id, group_concat(l.asset) linked,
         sum(a.recover)*t.pence-(s.inspection+s.downtime)*10000 net
  FROM Site s JOIN l ON s.id=l.site JOIN a USING(asset) JOIN t ON s.id=t.site AND t.seq=1
  GROUP BY s.id
), paths AS (
  SELECT DISTINCT s.id, CASE WHEN EXISTS (SELECT 1 FROM Bridge) THEN b.family ELSE r.class END target
  FROM Site s JOIN Route r ON s."primary"=r.asset AND r.start<=:d AND :d<r.end
  LEFT JOIN Bridge b ON r.class=b.class AND b.start<=:d AND :d<b.end
), gate AS (
  SELECT p.id, group_concat(DISTINCT target) paths,
    max(CASE WHEN c.status='active' THEN 2 WHEN c.status='pending' OR g.complete='no' THEN 1 ELSE 0 END) flag
  FROM paths p JOIN Register g ON g.class=p.target
  LEFT JOIN Contract c ON c.class=p.target AND c.start<=:d AND :d<c.end AND c.published<=:d
  GROUP BY p.id
)
SELECT n.id,linked,paths,flag,net FROM n JOIN gate USING(id)
"""


def relational(data: Data) -> Computation:
    linked, paths, coverage, net = {}, {}, {}, {}
    with closing(sqlite3.connect(":memory:")) as db:
        for table, records in dict({"Bridge": ()}, **data).items():
            header = SCHEMA[table]
            spec = ", ".join(f'"{c}" '+("INTEGER" if c in NUMBERS else "TEXT") for c in header)
            db.execute(f'CREATE TABLE "{table}" ({spec})')
            db.executemany(f'INSERT INTO "{table}" VALUES ({",".join("?" for _ in header)})', records)
        for site, connections, keys, gate, value in db.execute(QUERY, {"d":int(data["Plan"][0][1])}):
            linked[site] = sorted(connections.split(","))
            paths[site] = sorted(keys.split(","))
            coverage[site] = ("no","unknown","yes")[gate]
            net[site] = value
    return Computation(linked, paths, coverage, net)


def optimise(c: Computation):
    """Enumerate feasible subsets. Unknown coverage is a site-level uncertainty in this corpus."""
    flags = {"yes":(True,), "no":(False,), "unknown":(False,True)}
    require(sum(v == "unknown" for v in c.coverage.values()) <= 1, "joint uncertainty requires explicit worlds")
    worlds = []
    for a,b in product(flags[c.coverage["A"]], flags[c.coverage["B"]]):
        eligible = [s for s, ok in zip("AB",(a,b)) if ok]
        value = {"NONE":0, **{s:c.net[s] for s in eligible}}
        best = [s for s,v in value.items() if v == max(value.values())]
        winner = "NONE" if "NONE" in best else best[0] if len(best) == 1 else "REVIEW"
        worlds.append(dict(eligible=eligible, net=c.net, choice=winner))
    actions = {w["choice"] for w in worlds}
    return dict(worlds=worlds, expected=actions.pop() if len(actions) == 1 else "REVIEW")


def solve(data: Data):
    calculation = graph(data)
    require(calculation == relational(data), "relational and graph computations disagree")
    return optimise(calculation)


def service(data: Data, mode: str) -> str:
    """Materialised path joins and net values for BOTH alternatives. No ranking or recommendation."""
    require(mode in ("join","totals"), "invalid portfolio service")
    c = graph(data)
    records = ["Site | distinct linked assets | coverage keys"]
    for s in ("A","B"):
        records.append(f"{s} | {','.join(c.linked[s])} | {','.join(c.paths[s])}")
    if mode == "totals":
        records.append("Candidate net GBP before coverage")
        records.extend(f"{s} {v/10000:.4f}" for s,v in sorted(c.net.items()))
    return "\n".join(records)
