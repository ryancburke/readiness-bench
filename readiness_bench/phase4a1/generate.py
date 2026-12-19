"""Fresh synthetic evidence. Physical line allocations precede public meter encoding."""

import json
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from random import Random

from ..comparison.sites import ORDERS
from ..phase4a.domain import ALL, NORMAL, FLIP, LINES, RULES, Assignment, Evidence, Notice, Run, World
from ..phase4a.render import Display

ROOT = Path(__file__).parent
PLAN = json.loads((ROOT / "design.json").read_bytes())
VERSION = PLAN["version"]
VIEWS = tuple(PLAN["views"])
STATES = tuple(PLAN["states"])
NEUTRAL = ("RED", "BLUE")


@dataclass(frozen=True)
class Site:
    number: int
    style: Display
    reverse_rules: bool
    base: Evidence
    later: tuple[Assignment, ...]
    lines: tuple[str, ...]       # physical allocation in public event order
    delayed: tuple[str, ...]     # after delaying the second meter's transfer
    near: str
    controls: bool

    def physical(self, delay=False) -> tuple[World, ...]:
        return physical(self.delayed if delay else self.lines, self.base.runs)


def physical(lines: tuple[str, ...], runs: tuple[Run, ...]) -> tuple[World, ...]:
    """Private arithmetic on event labels, with no access to meter histories or notices."""
    worlds = []
    for rule in RULES:
        kg, kwh = [0, 0], [0, 0]
        for line, run in zip(lines, runs, strict=True):
            if rule == NORMAL and run.status != "production":
                continue
            index = LINES.index(line)
            kg[index] += run.kg
            kwh[index] += run.kwh
        delta = kwh[0]*kg[1] - kwh[1]*kg[0]
        choice = ("UNDEFINED" if not min(kg) else "TIE" if not delta else
                  "A" if delta > 0 else "B")
        worlds.append(World(rule, kg[0], kwh[0], kg[1], kwh[1], choice))
    return tuple(worlds)


def stream(*parts) -> Random:
    return Random("/".join(map(str, (PLAN["seed"], *parts))))


def flags(name, pair):
    values = [False, True] * 12
    stream("layout", name, *pair).shuffle(values)
    return values


def amounts(n, winners, near, pivot, must_change, same_mean, energy_proxy, *, attempts=200_000):
    """Two production runs and one changeover per line. Move one production run.
    Indices 0 and 3 are the candidate events for the transfer contrast.
    """
    rng = stream("draw", n)
    move = 0 if pivot == "A" else 3
    best, candidates = None, 0
    for _ in range(attempts):
        raw = rng.randbytes(12)
        kg = [40 + v for v in raw[:6]]
        e = [15 + v for v in raw[6:]]
        penalty = 0
        for rule, winner in zip(RULES, winners, strict=True):
            count = 3 if rule == ALL else 2
            a, b = sum(kg[:count]), sum(kg[3:3+count])
            x, y = sum(e[:count]), sum(e[3:3+count])
            left, right = x*b, y*a
            if left == right or x == y or a == b or (left > right) != (winner == "A"):
                break
            gap = 100 * abs(left-right)
            peak = max(left, right)
            if rule == near:
                if gap > PLAN["near_max_pct"] * peak:
                    break
            elif not PLAN["wide_min_pct"] * peak <= gap <= PLAN["wide_max_pct"] * peak:
                break
            # At least one of higher kWh and lower kg must agree with the
            # ratio. Prefer a single, counterbalanced proxy for both policies.
            if (x > y) != (a > b):
                penalty += 1
            elif ((x > y) == (left > right)) != energy_proxy[rule]:
                penalty += 2
            # Integer difference of the two sums of run rates under a common denominator.
            num, den = 0, 1
            for i in (*range(count), *range(3, 3+count)):
                num, den = num*kg[i] + (1 if i < 3 else -1)*e[i]*den, den*kg[i]
            if not num or ((num > 0) == (winner == "A")) != same_mean[rule]:
                break
            # Delay exactly one change date. The observation stays on its former line.
            sign = 1 if pivot == "A" else -1
            mass, energy = sign*kg[move], sign*e[move]
            shifted = (x-energy)*(b+mass) - (y+energy)*(a-mass)
            if shifted == 0 or (rule == ALL and ((shifted > 0) != (left > right)) != must_change):
                break
        else:
            candidates += 1
            if best is None or penalty < best[0]:
                best = (penalty, kg, e)
            if not penalty or candidates == 4:
                break
    if best is not None:
        return best[1:]
    raise RuntimeError(f"sampling exhausted at site {n}")


def build_site(n, order, first, pair, near, bits, controls):
    rng = stream("dates", n)
    meters = ["M7", "M8"]
    rng.shuffle(meters)
    anchor, moving = meters
    days = rng.choice([(x, y) for x in range(10, 17) for y in range(10, 17) if abs(x-y) >= 2])
    transition = dict(zip(meters, days))
    pivot = "A" if bits["pivot"] else "B"
    after = {pivot: moving, FLIP[pivot]: anchor}
    kg, energy = amounts(n, pair, near, pivot, bits["shift"],
                         {ALL: bits["all_mean"], NORMAL: bits["normal_mean"]},
                         {ALL: bits["all_kwh"], NORMAL: bits["normal_kwh"]})
    periods = []
    events = []
    for i, line in enumerate(LINES):
        m, old = after[line], after[FLIP[line]]
        periods += [(m, FLIP[line], 1, transition[m]), (m, line, transition[m], 21)]
        status = "production"
        events.append((line, m, transition[m], status, i*3))
        events.append((line, old, rng.randrange(1, transition[old]), status, i*3+1))
        if rng.randrange(2):
            events.append((line, m, rng.randrange(transition[m]+1, 21), "changeover", i*3+2))
        else:
            events.append((line, old, rng.randrange(1, transition[old]), "changeover", i*3+2))
    rng.shuffle(events)
    runs = tuple(Run(f"R{j}", m, day, status, kg[idx], energy[idx])
                 for j, (_, m, day, status, idx) in enumerate(events, 1))
    lines = tuple(l for l, *_ in events)
    delayed = tuple(FLIP[l] if m == moving and day == transition[m] else l for l, m, day, *_ in events)
    rng.shuffle(periods)
    index = next(j for j, (m, l, *_) in enumerate(periods) if (m, l) == (anchor, first))
    periods[0], periods[index] = periods[index], periods[0]
    moves = tuple(Assignment(f"T{j}", *row) for j, row in enumerate(periods, 1))
    later = tuple(a if a.meter == anchor else a._replace(
        start=a.start+int(a.start != 1), end=a.end+int(a.end != 21)) for a in moves)
    groups = ("G1", "G2") if bits["owner"] else ("G2", "G1")
    rng = stream("notices", n)
    notices = []
    for rule, group in zip(RULES, groups, strict=True):
        # Both groups have the same number of current notices. A local notice
        # can become applicable by extending just its end from day 20 to 21.
        notices.extend([(group, rng.choice((7, 15, 20)), 31, rule),
                        (group, rng.choice((1, 12, 19)) if bits["duplicate"] else 21, 31, rule),
                        ("P1", rng.choice((1, 13, 19)), 20, rule)])
    rng.shuffle(notices)
    rows = tuple(Notice(f"N{i}", *row) for i, row in enumerate(notices, 1))
    data = Evidence(runs, moves, groups[0], rows)
    style = Display(order, names=NEUTRAL if bits["red"] else NEUTRAL[::-1],
                    swap_codes=bits["codes"], energy_first=bits["energy"], swap_status=bits["status"])
    return Site(n, style, bits["reverse"], data, later, lines, delayed, near, controls)


def sites() -> list[Site]:
    all_sites = []
    names = ("pivot", "shift", "duplicate",
             "codes", "energy", "status", "all_mean", "normal_mean", "all_kwh", "normal_kwh")
    for pair in product(LINES, repeat=2):
        draws = {name: flags(name, pair) for name in names}
        catalogues = list(product((False, True), repeat=3))*3
        stream("catalogues", *pair).shuffle(catalogues)
        selected = stream("controls", *pair).sample(range(24), PLAN["control_sites_per_winner_pair"])
        for j, (order, first, near) in enumerate(product(ORDERS, LINES, RULES)):
            bits = {name: values[j] for name, values in draws.items()}
            bits.update(zip(("owner", "red", "reverse"), catalogues[j], strict=True))
            all_sites.append(build_site(len(all_sites)+1, order, first, pair, near, bits, j in selected))
    return all_sites


def project(site: Site, state: str) -> Evidence:
    """Sibling policies, local overrides and three distinct causes of ambiguity."""
    if state not in STATES:
        raise ValueError("unrecognised authority condition")
    f = site.base
    owners = {ALL: f.parent, NORMAL: "G2" if f.parent == "G1" else "G1"}
    parent = owners[ALL]
    if state in ("group_normal", "plant_all", "missing"):
        parent = owners[NORMAL]
    if state.startswith("plant_conflict"):
        parent = state[-2:].upper()
    rows = []
    for n in f.notices:
        if n.scope == "P1":
            if state == "plant_"+n.rule.lower() or state.startswith("plant_conflict"):
                n = n._replace(end=f.report+1)
        elif state in ("missing", "group_conflict"):
            n = n._replace(scope=owners[ALL])
        rows.append(n)
    return replace(f, parent=parent, notices=tuple(rows))
