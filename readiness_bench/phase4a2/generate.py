"""Fresh, exposed rehearsal factories. No confirmation seed, split or generation mode."""

from collections import Counter
from dataclasses import dataclass, replace
from itertools import product
from random import Random

from ..comparison.sites import ORDERS
from ..phase4a.domain import LINES, RULES, Assignment, Notice, Run, World
from ..phase4a.render import Display
from ..phase4a1.generate import NEUTRAL, physical
from ..phase4a1b.config import History
from ..phase4a1b.generate import amounts
from . import BLOCKS, PLAN, require, stream

METERS = ("M1", "M2", "M3", "M4")
GROUPS = ("G1", "G2")
GAPS = tuple(product(("near", "wide"), repeat=2))


@dataclass(frozen=True)
class Factory:
    site: int
    block: str
    facts: History
    lines: tuple[str, ...]
    style: Display
    reverse: bool
    alternate: bool
    boundary: int
    old_first: bool
    diagnostic: bool
    gaps: tuple[str, str]

    def truth(self, facts: History) -> tuple[World, ...]:
        """Ticket identity survives row permutations and changes to readings."""
        assigned = dict(zip((r.id for r in self.facts.runs), self.lines, strict=True))
        return physical(tuple(assigned[r.id] for r in facts.runs), facts.runs)

    def physical(self) -> tuple[World, ...]:
        return self.truth(self.facts)

    def state(self, name: str) -> History:
        """All four authority labels are manufactured, never read from a solved case."""
        live = {
            "missing": ((), ()), "group_conflict": (RULES, ()),
            "group_all": (RULES[:1], ()), "group_normal": (RULES[1:], ()),
            "plant_all": (RULES, RULES[:1]), "plant_normal": (RULES, RULES[1:])
        }[name]
        scopes = dict(zip((self.facts.parent, "P1"), live, strict=True))
        return replace(self.facts, notices=tuple(
            n._replace(end=self.facts.report + int(n.rule in scopes[n.scope]))
            if n.scope in scopes else n for n in self.facts.notices))


def dispatch(rng: Random, report: int):
    """Dispatch pairs of readings, then issue a time-valid meter assignment per ticket."""
    for _ in range(1000):
        days = sorted(rng.sample(range(1, report+1), 4))
        events = [(m, day, line) for day in days
                  for m, line in zip(rng.sample(METERS, 2), rng.sample(LINES, 2), strict=True)]
        counts = Counter(m for m, _, _ in events)
        if sorted(counts.values()) != [1, 2, 2, 3]:
            continue
        roster = []
        for meter in METERS:
            visits = [(d, line) for m, d, line in events if m == meter]
            starts = [1] + [rng.randint(u+1, v) for (u, _), (v, _) in zip(visits, visits[1:])]
            for (_, line), lo, hi in zip(visits, starts, starts[1:]+[21], strict=True):
                roster.append((meter, line, lo, hi))
        if any(len({l for m, l, _, _ in roster if m == meter}) > 1 for meter in METERS):
            return events, roster
    raise ValueError("unfilled dispatch site")


def calendar(rng: Random, report: int):
    """Schedule each meter first. Sample an event from each interval, including simultaneous use."""
    for _ in range(5000):
        roster, events = [], []
        for m, n in zip(METERS, rng.sample([1, 2, 2, 3], 4), strict=True):
            starts = [1] + sorted(rng.sample(range(2, report+1), n-1))
            for lo, hi in zip(starts, starts[1:]+[21], strict=True):
                line = rng.choice(LINES)
                roster.append((m, line, lo, hi))
                events.append((m, rng.randint(lo, min(hi-1, report)), line))
        if (sum(l == "A" for _, _, l in events) == 4 and len({d for _, d, _ in events}) == 7
                and any(len({l for m, l, _, _ in roster if m == meter}) > 1 for meter in METERS)):
            return events, roster
    raise ValueError("unfilled calendar site")


def occupancy(events, windows, rng):
    """Move a ticket to another valid meter on the same line, leaving an empty interval.

    Keep both busy and singly occupied histories. Do this before drawing amounts
    and statuses. Never place two readings on the same meter on the same day.
    """
    if rng.randrange(3) == 0:
        return
    used = {(m, d) for m, d, _ in events}
    counts = Counter(m for m, _, _ in events)
    eligible = [(i, (m, day, line))
                for i, (old, day, line) in enumerate(events) if counts[old] > 1
                for m, owner, start, end in windows
                if owner == line and start <= day < end and (m, day) not in used]
    if eligible:
        i, events_new = rng.choice(eligible)
        events[i] = events_new


def make(site, block, pair, order, gaps, diagnostic, alternate, split):
    rng = stream(split, "assignment", site)
    report = rng.choice((17, 18, 19))
    events, windows = (dispatch if block == BLOCKS[0] else calendar)(rng, report)
    occupancy(events, windows, stream(split, "occupancy", site))
    rng.shuffle(windows)
    moves = tuple(Assignment(f"T{i}", *row) for i, row in enumerate(windows, 1))
    # Preserve the old quantity distribution for comparability, with new draws.
    kg, e = amounts(stream(split, "amount", site), pair, gaps)
    rng.shuffle(events)
    tickets = [event for line in LINES for event in events if event[2] == line]
    ids = rng.sample(range(8), 8)
    runs = tuple(Run(f"R{i}", tickets[j][0], tickets[j][1],
                     "changeover" if j % 4 == 3 else "production", kg[j], e[j])
                 for i, j in enumerate(ids, 1))
    lines = tuple(tickets[j][2] for j in ids)
    rng = stream(split, "registry", site)
    parent, other = rng.sample(GROUPS, 2)
    rows = [(scope, rng.randint(2, report-2), report, rule) for scope in (parent, "P1") for rule in RULES]
    # The other group has one current rule and one inactive notice.
    rows += [(other, report-3, 29, rng.choice(RULES)), (other, report+1, 30, rng.choice(RULES))]
    rng.shuffle(rows)
    notices = tuple(Notice(f"N{i}", *row) for i, row in enumerate(rows, 1))
    evidence = History(runs, moves, parent, notices, report)
    evidence.validate()
    rng = stream(split, "presentation", site)
    style = Display(order, names=rng.choice((NEUTRAL, NEUTRAL[::-1])), energy_first=rng.choice((True, False)),
                    swap_codes=rng.choice((True, False)), swap_status=rng.choice((True, False)))
    f = Factory(site, block, evidence, lines, style, rng.choice((True, False)), alternate,
                report+rng.choice((0, 1)), rng.choice((True, False)), diagnostic, gaps)
    require(tuple(w.choice for w in f.truth(evidence)) == pair, "ticket allocation")
    return f


def factories(*, clarity=False) -> list[Factory]:
    if clarity:
        return [make(101+i, BLOCKS[i % 2], tuple(pair), ORDERS[i % 6], ("wide", "wide"),
                     False, i % 2 == 0, "reader") for i, pair in enumerate(
                         ("AB", "BA", "AB", "BA", "AA", "BB", "BA"))]
    result = []
    for b, block in enumerate(BLOCKS):
        for j, pair in enumerate(product(LINES, repeat=2)):
            seq = stream(block, pair, "order").sample(ORDERS, 6)
            # Each order once per winner pair. Rotate the extra two gap combinations.
            for k, order in enumerate(seq):
                gaps = GAPS[(0, 1, 3, 2, 0, 3)[k] ^ j ^ b]
                selected = k == (0 if (j+b) % 2 else 4)
                result.append(make(len(result)+1, block, pair, order, gaps, selected,
                                   k in (0, 2, 3), "development"))
    require(len(result) == len(BLOCKS)*PLAN["sites_per_block"], "site count")
    return result
