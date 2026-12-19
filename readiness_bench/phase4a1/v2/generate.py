"""Exposed v2 factories. Draw observations and transfer proposals on separate streams."""

import json
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from random import Random

from ...phase4a.domain import FLIP, LINES, RULES, Assignment, Evidence, Notice, Run
from ...phase4a.render import Display
from ..generate import NEUTRAL, ORDERS, PLAN as LEGACY, Site, amounts, physical
from ..text import decode as read_case

ROOT = Path(__file__).parent
PLAN = json.loads((ROOT / "design.json").read_bytes())
VERSION = PLAN["version"]
VIEWS = tuple(PLAN["views"])
METERS = ("M7", "M8")
OTHER = dict(zip(METERS, METERS[::-1]))


class DatedEvidence(Evidence):
    # A new contract explicitly opted into by the v2 reader only.
    report_days = (*PLAN["report_days"], max(PLAN["report_days"])+1)


def decode(text: str):
    return read_case(text, evidence_type=DatedEvidence)


@dataclass(frozen=True)
class Factory(Site):
    exchanged: tuple[str, ...]
    delay: int
    profile: str
    local_rule: str


def stream(*parts) -> Random:
    return Random("/".join(map(str, (PLAN["seed"], *parts))))


def schedule(n, report, pivot, boundary):
    """Condition independent proposals on coverage, rankability and a one-event delay.

    One preselected production event on the pivot line is the intervention target.
    Physical lines exist before choosing which meter can encode each reading.
    In the overlap both meters serve the same line. Elsewhere they serve opposites.
    """
    dates, windows, routing = (stream(name, n) for name in ("readings", "windows", "routing"))
    labels = tuple(l for l in LINES for _ in range(3))
    moved = labels.index(pivot)
    after = dict(zip(METERS, routing.sample(LINES, 2)))
    moving = next(m for m in METERS if after[m] == pivot)
    anchor = OTHER[moving]
    for _ in range(100_000):
        days = dates.sample(range(1, report+1), 6)
        start = dict(zip(METERS, windows.sample(range(10, report+1), 2)))
        lo, hi = sorted(start.values())
        if hi-lo < 2 or days[moved] < start[moving]:
            continue
        if boundary:
            if days[moved] != start[moving]:
                continue
        elif set(start.values()).intersection(days):
            continue
        meters, exchanged = [], []
        for i, (line, day) in enumerate(zip(labels, days, strict=True)):
            possible = [m for m in METERS if (after[m] == line) == (day >= start[m])]
            if i == moved:
                possible = [moving]
            elif start[moving] <= day <= days[moved] and moving in possible:
                possible.remove(moving)
            if not possible:
                break
            meters.append(routing.choice(possible))
            exchanged.append(line if lo <= day < hi else FLIP[line])
        else:
            production = (0, 1, 3, 4)
            if len({meters[i] for i in production}) != 2 or len({exchanged[i] for i in production}) != 2:
                continue
            events = list(zip(labels, meters, days, exchanged, range(6), strict=True))
            routing.shuffle(events)
            return events, after, start, anchor, days[moved]+1-start[moving]
    raise RuntimeError(f"no viable history at factory {n}")


def notifications(n, owners, report, profile):
    rng = stream("notices", n)
    notices = []
    for group, rule in zip(owners, RULES, strict=True):
        # Distinguish future sole coverage, opposing future policy and a currently
        # effective duplicate. The inactive twin can never change record counts.
        first = rng.choice((3, 10, 15)) if profile == "opposing" else report
        second = {"sole": report+2, "opposing": report+1, "duplicate": rng.choice((1, 12, 16))}[profile]
        scope = owners[1-owners.index(group)] if profile == "opposing" else group
        notices.extend([(group, first, 31, rule), (scope, second, 31, rule),
                        ("P1", rng.choice((1, 13, 16)), report, rule)])
    rng.shuffle(notices)
    return tuple(Notice(f"N{i}", *row) for i, row in enumerate(notices, 1))


def factory(n, order, first, pair, near, bits, controls, report, profile, boundary):
    pivot = "A" if bits["pivot"] else "B"
    events, after, start, anchor, delay = schedule(n, report, pivot, boundary)
    kg, energy = amounts(f"{VERSION}/{PLAN['seed']}/{n}", pair, near, pivot, bits["shift"],
                         {r: bits[r+"_mean"] for r in RULES}, {r: bits[r+"_kwh"] for r in RULES},
                         attempts=1_000_000)
    runs = tuple(Run(f"R{j}", m, day, "changeover" if idx % 3 == 2 else "production",
                     kg[idx], energy[idx]) for j, (_, m, day, _, idx) in enumerate(events, 1))
    lines = tuple(l for l, *_ in events)
    swapped = tuple(l for _, _, _, l, _ in events)
    delayed = tuple(FLIP[l] if idx == 3*LINES.index(pivot) else l for l, *_, idx in events)
    if any(w.choice not in LINES for w in physical(swapped, runs)):
        raise ValueError("unrankable meter twin")
    periods = []
    for m, line in after.items():
        periods.extend([(m, FLIP[line], 1, start[m]), (m, line, start[m], 21)])
    stream("periods", n).shuffle(periods)
    periods.sort(key=lambda row: row[:2] != (anchor, first))
    moves = tuple(Assignment(f"T{j}", *row) for j, row in enumerate(periods, 1))
    later = tuple(a if a.meter == anchor else a._replace(
        start=a.start+delay*int(a.start != 1), end=a.end+delay*int(a.end != 21)) for a in moves)
    groups = ("G1", "G2") if bits["owner"] else ("G2", "G1")
    data = DatedEvidence(runs, moves, groups[0], notifications(n, groups, report, profile), report)
    style = Display(order, names=NEUTRAL if bits["red"] else NEUTRAL[::-1],
                    swap_codes=bits["codes"], energy_first=bits["energy"], swap_status=bits["status"])
    return Factory(n, style, bits["reverse"], data, later, lines, delayed, near, controls,
                   swapped, delay, profile, RULES[int(bits["local"])])


def sites() -> list[Factory]:
    # The numeric sampler, state semantics and display controls are inherited.
    for key in LEGACY.keys() - {"version", "seed", "predecessor"}:
        if PLAN[key] != LEGACY[key]:
            raise ValueError(f"unexpected change to inherited {key}")
    factories = []
    names = ("pivot", "shift", "local", "codes", "energy", "status",
             "ALL_mean", "NORMAL_mean", "ALL_kwh", "NORMAL_kwh")
    for pair in product(LINES, repeat=2):
        def shuffle(name, values):
            stream("layout", name, *pair).shuffle(values)
            return values
        draws = {name: shuffle(name, [False, True]*12) for name in names}
        catalogues = shuffle("catalogue", list(product((False, True), repeat=3))*3)
        # Each report date and profile occurs eight times per winner pair.
        reports = shuffle("reports", PLAN["report_days"]*8)
        profiles = shuffle("profiles", PLAN["notice_profiles"]*8)
        boundary = shuffle("boundary", [True, False, False, False]*6)
        selected = stream("controls", *pair).sample(range(24), PLAN["control_sites_per_winner_pair"])
        for j, (order, first, near) in enumerate(product(ORDERS, LINES, RULES)):
            bits = {name: values[j] for name, values in draws.items()}
            bits.update(zip(("owner", "red", "reverse"), catalogues[j], strict=True))
            factories.append(factory(len(factories)+1, order, first, pair, near, bits, j in selected,
                                     reports[j], profiles[j], boundary[j]))
    return factories
