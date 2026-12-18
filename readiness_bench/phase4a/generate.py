"""Development-only factories. Assign physical lines before compiling meter evidence."""

import json
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import product
from pathlib import Path
from random import Random

from ..comparison.sites import ORDERS
from .domain import ALL, FLIP, LINES, RULES, Assignment, Evidence, Notice, Run, World

ROOT = Path(__file__).parent
PLAN = json.loads((ROOT / "design.json").read_bytes())
SEED = PLAN["seed"]


@dataclass(frozen=True)
class Factory:
    slot: int
    order: str
    direct: bool
    base: Evidence
    truth: tuple[World, ...]  # from physical events before any join or rendering

    @property
    def stable(self):
        return self.truth[0].choice == self.truth[1].choice


def sample(rng: Random, winners: tuple, profiles: tuple, change: int):
    for _ in range(50000):
        events = []
        boundary_line = rng.choice(LINES)
        for line in LINES:
            days = [rng.randrange(1, change), change if line == boundary_line else rng.randrange(change, 21),
                    rng.randrange(1, 21)]
            rng.shuffle(days)
            for day, kind in zip(days, ("production", "production", "changeover"), strict=True):
                events.append((line, day, kind, rng.randrange(30, 250), rng.randrange(10, 201)))
        worlds = []
        for rule, winner, profile in zip(RULES, winners, profiles, strict=True):
            totals = []
            for line in LINES:
                rows = [(kg, kwh) for l, _, kind, kg, kwh in events if l == line
                        and (rule == ALL or kind == "production")]
                totals.extend((sum(x for x, _ in rows), sum(y for _, y in rows)))
            a, x, b, y = totals
            left, right = x*b, y*a
            if (left == right or x == y or a == b or ("A" if left > right else "B") != winner
                    or not 5 * max(left, right) <= 100 * abs(left - right) <= 65 * max(left, right)):
                break
            # E and K indicate success solely by larger energy or smaller output.
            # D means both succeed. Both cannot fail for positive, unequal totals.
            category = "K" if (left > right) != (x > y) else "E" if (left > right) == (a > b) else "D"
            if category != profile[0]:
                break
            # Equal eligible counts per line here, so comparing sums compares means.
            diff = sum(Fraction(kwh if line == "A" else -kwh, kg)
                       for line, _, status, kg, kwh in events if rule == ALL or status == "production")
            if not diff or ((diff > 0) == (left > right)) != (profile[1] == "1"):
                break
            worlds.append(World(rule, *totals, winner))
        if len(worlds) == 2:
            rng.shuffle(events)
            return events, tuple(worlds)
    raise RuntimeError("development sampling exhausted")


def factory(slot, order, a, n, first) -> Factory:
    rng = Random(f"{SEED}/factory/{slot}")
    change = rng.randint(8, 14)
    wave, block = divmod((slot - 1) // 8, len(ORDERS))
    pool = PLAN["profiles"]["stable" if a == n else "reversal"].copy()
    suffix = "/second" if wave else ""
    Random(f"{SEED}/profiles/{a}/{n}{suffix}").shuffle(pool)
    pair = pool[block * 2 + int(first == "B")]
    events, truth = sample(Random(f"{SEED}/draw/{slot}"), (a, n), (pair[:2], pair[2:]), change)
    old = {"M7": rng.choice(LINES)}
    old["M8"] = FLIP[old["M7"]]
    periods = [(m, line, 1, change) for m, line in old.items()]
    periods += [(m, FLIP[line], change, 21) for m, line in old.items()]
    rng.shuffle(periods)
    j = next(i for i, row in enumerate(periods) if row[1] == first)
    periods[0], periods[j] = periods[j], periods[0]
    moves = tuple(Assignment(f"T{i}", *row) for i, row in enumerate(periods, 1))
    runs = []
    for i, (line, day, kind, kg, kwh) in enumerate(events, 1):
        m = "M7" if (old["M7"] == line) == (day < change) else "M8"
        runs.append(Run(f"R{i}", m, day, kind, kg, kwh))
    parent = rng.choice(("G1", "G2"))
    old_rule, future_rule = rng.sample(RULES, 2)
    notices = (Notice("N1", "P1", 1, 20, old_rule), Notice("N2", parent, 21, 31, future_rule))
    # Complete the missing half of the 3G map's factorial. Without the second
    # block, scope + first line + order determine agreement on conflict cases.
    direct = ((a == n) ^ (first == "A") ^ (block in (1, 2, 5)) ^ bool(wave))
    return Factory(slot, order, direct, Evidence(tuple(runs), moves, parent, notices), truth)


def factories() -> list[Factory]:
    cells = list(product(ORDERS, LINES, LINES, LINES)) * 2
    return [factory(i, *cell) for i, cell in enumerate(cells, 1)]


def project(site: Factory, assigned: str, *, hidden=False, conflict=False) -> Evidence:
    """Vary the scope edges, holding record count, rule frequency, dates and IDs fixed."""
    if assigned not in RULES or (hidden and conflict):
        raise ValueError("invalid projection")
    data = site.base
    rows = list(data.notices)
    rng = Random(f"{SEED}/notices/{site.slot}")
    names = rng.sample(range(1, 10), 6)
    other = "G2" if data.parent == "G1" else "G1"
    preferred = "P1" if site.direct else data.parent
    fallback = rng.choice(RULES)
    for j, rule in enumerate((*RULES, *RULES), 3):
        scope = other
        if not hidden:
            if j < 5 and (conflict or rule == assigned):
                scope = preferred
            elif j >= 5 and site.direct and rule == fallback:
                scope = data.parent
        rows.append(Notice(f"N{j}", scope, rng.choice((1, 7, 15, 20)), rng.choice((21, 31)), rule))
    rows = [n._replace(id=f"N{names[int(n.id[1:])-1]}") for n in rows]
    rng.shuffle(rows)
    return replace(data, notices=tuple(rows))


def evidence(site: Factory, state: str, variant="base") -> Evidence:
    if state == "UNKNOWN":
        data = project(site, ALL, hidden=True)
    elif state == "CONFLICT":
        data = project(site, ALL, conflict=True)
    else:
        data = project(site, state)
    return present(data, variant)


def present(data: Evidence, variant: str) -> Evidence:
    if variant == "entity":
        return replace(data, assignments=tuple(a._replace(line=FLIP[a.line]) for a in data.assignments))
    if variant == "rows":
        return replace(data, runs=data.runs[::-1], assignments=data.assignments[::-1])
    if variant == "notices":
        return replace(data, notices=data.notices[::-1])
    if variant not in ("base", "options", "aliases", "lower"):
        raise ValueError("unknown variant")
    return data
