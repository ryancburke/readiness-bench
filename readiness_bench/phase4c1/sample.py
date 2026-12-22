"""One partition of the exposed 4A.4 units. No model outcomes, score files or alternate seeds."""

from collections import Counter
from functools import lru_cache
from itertools import combinations, product

from ..phase4a3 import anchor, portfolio
from ..phase4a4 import investment
from . import PLAN, TASKS, rank, require


@lru_cache(maxsize=1)
def frame():
    """Only synthetic design strata. No request or response identifiers."""
    metadata = {}
    for u in anchor.factories():
        pair = "".join(w.choice for w in u.physical())
        metadata["anchor", u.site] = dict(block=u.block, pair=pair, gaps=u.gaps,
                                          basis=anchor.revisions(u, "core")[1])
    for u in portfolio.portfolios():
        margin = investment.ticket(u).margin
        metadata["allocation", u.site] = dict(block=u.block, high=u.high,
                                               band="edge" if margin == 1 else "small" if margin <= 60 else "wide")
    return metadata


def partition(task, block, offset):
    """First exact cover in seeded order. Four disjoint groups of six exhaust each block."""
    info = {i: row for (t, i), row in frame().items() if t == task and row["block"] == block}
    field = "pair" if task == "anchor" else "band"
    pools = {v: sorted(i for i, row in info.items() if row[field] == v)
             for v in sorted({row[field] for row in info.values()})}

    def quotas(g):
        if task == "allocation":
            return dict(edge=1, small=2, wide=3)
        extra = "A" if (g + offset) % 2 == 0 else "B"
        return {p: 1 + int(p[0] == extra) for p in pools}

    @lru_cache(maxsize=2)
    def candidates(parity):
        groups = []
        choices = [combinations(pools[v], n) for v, n in quotas(parity).items()]
        for parts in product(*choices):
            ids = tuple(sorted(i for part in parts for i in part))
            rows = [info[i] for i in ids]
            if task == "anchor":
                if sum(r["basis"] == "gross" for r in rows) != 3:
                    continue
                if any(not 2 <= sum(r["gaps"][j] == "near" for r in rows) <= 4 for j in (0, 1)):
                    continue
            elif sum(r["high"] == "A" for r in rows) != 3:
                continue
            groups.append(ids)
        return sorted(groups, key=lambda ids: rank("partition", task, block, *ids))

    def solve(g, unused):
        if g == 4:
            return [] if not unused else None
        for ids in candidates(g % 2):
            if unused.issuperset(ids):
                tail = solve(g + 1, unused.difference(ids))
                if tail is not None:
                    return [ids, *tail]
        return None

    parts = solve(0, set(info))
    require(parts is not None and sorted(sum(parts, ())) == sorted(info), "infeasible partition")
    return parts


@lru_cache(maxsize=1)
def draw():
    groups = {t: {b: partition(t, b, j) for j, b in enumerate(PLAN["blocks"][t])} for t in TASKS}
    # One shared column. Every unit occurs in exactly one of the four possible panels.
    index = int(rank("draw"), 16) % 4
    selected = {}
    for t in TASKS:
        ids = [i for parts in groups[t].values() for i in parts[index]]
        require(len(set(ids)) == 12, "wrong sample size")
        selected[t] = sorted(ids)
    return dict(column=index, partitions=groups, selected=selected)


def layout(task):
    """Assign rotation within generator strata, row flag and probe by separate rank streams."""
    info = frame()
    ids = draw()["selected"][task]
    result = {}
    for j, b in enumerate(PLAN["blocks"][task]):
        group = [i for i in ids if info[task, i]["block"] == b]
        reverse = sorted(group, key=lambda i: rank("row", task, i))[:3]
        order = sorted(group, key=lambda i: rank("probe", task, i))
        for i, state in zip(order, PLAN["diagnostic_states"][task][j], strict=True):
            result[i] = dict(reverse=i in reverse, diagnostic=state)
    energy = task == "anchor"
    base = ("A", "B", "INSUFFICIENT") if energy else ("A", "NONE", "B", "REVIEW")
    field = "pair" if energy else "high"
    for label in sorted({info[task, i][field] for i in ids}):
        group = [i for i in ids if info[task, i][field] == label]
        rotations = [0, 1, 2] if energy else [0, 1, 2, 3, 0, 2] if label == "A" else [0, 1, 2, 3, 1, 3]
        for i, k in zip(sorted(group, key=lambda i: rank("options", task, i)), rotations, strict=True):
            result[i]["options"] = base[k:] + base[:k]
    require(Counter(x["reverse"] for x in result.values()) == {False: 6, True: 6}, "row imbalance")
    return result
