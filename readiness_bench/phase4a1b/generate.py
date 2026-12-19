"""Freeze paired physical histories, independently sampled quantities and authority labels."""

from collections import Counter
from dataclasses import dataclass
from itertools import product

from ..comparison.sites import ORDERS
from ..phase4a.domain import FLIP, LINES, RULES, Assignment, Notice, Run
from ..phase4a.render import Display
from ..phase4a1.generate import NEUTRAL, Site, physical
from ..phase4a1.diagnostics import require
from .config import BLOCKS, PLAN, History, stream
from .histories import events_first, roster_first


@dataclass(frozen=True)
class Factory(Site):
    block: str
    switched: tuple[str, ...]
    reissued: tuple[str, ...]
    exchanged: tuple[Assignment, ...]
    relabelled: tuple[Assignment, ...]
    focus: str
    duplicate_local: str


def amounts(rng, winners, margins):
    """Three production tickets and one changeover per line. No notice or meter inputs."""
    for attempt in range(500_000):
        values = rng.randbytes(16)
        kg = [40+n for n in values[:8]]
        e = [15+n for n in values[8:]]
        for size, desired, band in zip((4, 3), winners, margins, strict=True):
            left = sum(e[:size])*sum(kg[4:4+size])
            right = sum(e[4:4+size])*sum(kg[:size])
            if left == right or (left > right) != (desired == "A"):
                break
            gap, peak = 100*abs(left-right), max(left, right)
            if band == "near":
                if gap > PLAN["near_max_pct"]*peak:
                    break
            elif not PLAN["wide_min_pct"]*peak <= gap <= PLAN["wide_max_pct"]*peak:
                break
        else:
            return kg, e
    raise RuntimeError(f"unfilled numerical stratum {winners} {margins}")


def notices(rng, report, owner):
    # Active and future notices are independent of ticket roles and magnitudes.
    other = "G2" if owner == "G1" else "G1"
    rows = []
    for group, rule in zip((owner, other), RULES, strict=True):
        rows.extend([(group, report, 31, rule), (group, report+2, 31, rule),
                     ("P1", rng.choice((2, 11, 14)), report, rule)])
    rng.shuffle(rows)
    return tuple(Notice(f"N{i}", *row) for i, row in enumerate(rows, 1))


def factory(block, number, order, winners, margins, count, bits):
    rng = stream(block, "routing", number)
    report = bits["report"]
    meters = rng.sample(History.meter_sets[count-3], count)
    generator = events_first if block == BLOCKS[0] else roster_first
    periods, tickets = generator(rng, meters, report, bits["switches"])
    u, v, w = meters[:3]
    alternate = {u: v, v: u}
    pivot = next(t.day for t in tickets if t.role == "pivot")
    rng.shuffle(periods)
    # The first row is unchanged even on trials editing two meter identifiers.
    safe = [a for a in periods if (a.meter in alternate and a.start == 1) or
            (a.meter == w and a.start == 1) or a.meter not in meters[:3]]
    first = rng.choice(safe)
    periods.remove(first)
    periods.insert(0, first)
    moves = tuple(Assignment(f"T{i}", *a) for i, a in enumerate(periods, 1))
    exchanged = tuple(a._replace(meter=alternate[a.meter]) if a.meter in alternate and a.start > 1 else a
                      for a in moves)
    relabelled = tuple(a._replace(line=FLIP[a.line]) if a.meter == u and a.start > 1 else a for a in moves)
    later = tuple(a._replace(start=a.start+int(a.start == pivot), end=a.end+int(a.end == pivot))
                  if a.meter == w else a for a in moves)
    sorted_tickets = []
    for line in LINES:
        group = [t for t in tickets if t.line == line]
        changeover = rng.choice([t for t in group if not t.role])
        group.remove(changeover)
        rng.shuffle(group)
        sorted_tickets.extend([*group, changeover])
    order_indices = rng.sample(range(8), 8)
    ordered = [sorted_tickets[i] for i in order_indices]
    lines = tuple(t.line for t in ordered)

    def alternative(roles):
        return tuple(FLIP[t.line] if t.role in roles else t.line for t in ordered)

    swapped, reissued, delayed = map(alternative, ({"u", "v"}, {"u"}, {"pivot"}))
    numeric = stream(block, "quantities", number)
    for _ in range(100):
        kg, e = amounts(numeric, winners, margins)
        runs = tuple(Run(f"R{j}", t.meter, t.day, "changeover" if i % 4 == 3 else "production",
                         kg[i], e[i]) for j, (i, t) in enumerate(zip(order_indices, ordered, strict=True), 1))
        if all(r.choice in LINES for allocation in (swapped, reissued, delayed) for r in physical(allocation, runs)):
            break
    else:
        raise RuntimeError("unrankable meter contrast")
    rows = notices(stream(block, "notices", number), report, bits["owner"])
    style = Display(order, names=NEUTRAL if bits["red"] else NEUTRAL[::-1],
                    swap_codes=bits["codes"], energy_first=bits["energy"], swap_status=bits["status"])
    return Factory(number, style, bits["reverse"], History(runs, moves, bits["owner"], rows, report),
                   later, lines, delayed, "/".join(margins), bits["controls"], block,
                   swapped, reissued, exchanged, relabelled, bits["focus"], bits["duplicate_local"])


def sites():
    result = []
    for block in BLOCKS:
        for winners in product(LINES, repeat=2):
            def shuffled(name, options):
                values = list(options)
                require(12 % len(values) == 0, "uneven layout")
                values *= 12//len(values)
                stream(block, *winners, name).shuffle(values)
                return values
            # Within each winner pair every meter count occurs in every gap stratum.
            strata = shuffled("cells", product(PLAN["meter_counts"], product(("near", "wide"), repeat=2)))
            draws = {name: shuffled(name, [False, True]) for name in
                     ("codes", "energy", "status", "red", "reverse")}
            draws.update(report=shuffled("clock", PLAN["reports"]), owner=shuffled("owner", ("G1", "G2")),
                         switches=shuffled("changes", product((False, True), repeat=2)),
                         controls=shuffled("controls", (True, False, False, False, False, False)),
                         focus=shuffled("focus", RULES), duplicate_local=shuffled("local", RULES))
            for j, order in enumerate(ORDERS*2):
                count, margins = strata[j]
                bits = {name: values[j] for name, values in draws.items()}
                result.append(factory(block, len(result)+1, order, winners, margins, count, bits))
    return result
