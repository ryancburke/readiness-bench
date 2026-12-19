"""Two proposal mechanisms. Private tickets carry physical lines before public row IDs exist."""

from typing import NamedTuple

from ..phase4a.domain import FLIP, LINES


class Ticket(NamedTuple):
    meter: str
    day: int
    line: str
    role: str = ""


class Window(NamedTuple):
    meter: str
    line: str
    start: int
    end: int


def events_first(rng, meters, report, switches):
    """Start from eight dated physical readings and find compatible meter histories."""
    u, v, w, *others = meters
    for _ in range(50000):
        days = rng.sample(range(1, report+1), 8)
        line = dict(zip(days, rng.sample(list(LINES)*4, 8), strict=True))
        first, middle, last = sorted(days[:3])
        if last < 10 or last >= report or line[first] != line[last] or line[first] == line[middle]:
            continue
        x, y = days[3:5]
        if line[x] == line[y]:
            continue
        before = days[5+len(others):]
        if min(x, y) <= max(before)+1:
            continue
        shared = rng.randint(max(before)+1, min(x, y))
        separate = rng.randint(first+1, middle)
        if shared in (separate, last, last+1):
            continue
        past = {m: FLIP[line[d]] if change else line[d]
                for m, d, change in zip((u, v), (x, y), switches, strict=True)}
        def candidates(d):
            wp = line[middle] if separate <= d < last else line[first]
            return [m for m, old in {**past, w: wp}.items() if old == line[d]]
        if not all(candidates(d) for d in before):
            continue
        tickets = [Ticket(u, x, line[x], "u"), Ticket(v, y, line[y], "v"),
                   Ticket(w, first, line[first]), Ticket(w, middle, line[middle]),
                   Ticket(w, last, line[last], "pivot")]
        periods = [Window(w, line[first], 1, separate), Window(w, line[middle], separate, last),
                   Window(w, line[last], last, 21)]
        for m, d in ((u, x), (v, y)):
            periods += [Window(m, past[m], 1, shared), Window(m, line[d], shared, 21)]
        for d in before:
            choices = candidates(d)
            tickets.append(Ticket(rng.choice(choices), d, line[d]))
        for m, d in zip(others, days[5:5+len(others)], strict=True):
            tickets.append(Ticket(m, d, line[d]))
            periods.append(Window(m, line[d], 1, 21))
        return periods, tickets
    raise RuntimeError("no event-first encoding")


def roster_first(rng, meters, report, switches):
    """Start from a maintenance roster. Draw tickets within windows, then balance workload."""
    u, v, w, *others = meters
    for _ in range(50000):
        day = rng.randint(10, report-1)
        early = rng.randint(3, day-2)
        shared = rng.choice([t for t in range(4, report) if t not in (early, day, day+1)])
        windows = []
        end_lines = rng.sample(LINES, 2)
        for m, line, moves in zip((u, v), end_lines, switches, strict=True):
            windows += [Window(m, FLIP[line] if moves else line, 1, shared), Window(m, line, shared, 21)]
        line = rng.choice(LINES)
        windows += [Window(w, line, 1, early), Window(w, FLIP[line], early, day), Window(w, line, day, 21)]
        for m in others:
            old = rng.choice(LINES)
            if rng.randrange(2):
                windows.append(Window(m, old, 1, 21))
            else:
                start = rng.randint(4, report-1)
                windows += [Window(m, old, 1, start), Window(m, rng.choice(LINES), start, 21)]
        # Keep one productive reading on each affected final assignment and observe
        # all three successive intervals of the independently moving meter.
        selected = [windows[j] for j in (1, 3, 6, 4, 5)]
        selected += [rng.choice([a for a in windows if a.meter == m]) for m in others]
        pool = [a for a in windows if a.start == 1 or a.meter in others]
        selected += rng.choices(pool, k=8-len(selected))
        if sum(a.line == "A" for a in selected) != 4:
            continue
        tickets = []
        used = {day}
        for i, a in enumerate(selected):
            options = sorted(set(range(a.start, min(a.end, report+1)))-used)
            if i != 2 and not options:
                break
            d = day if i == 2 else rng.choice(options)
            used.add(d)
            tickets.append(Ticket(a.meter, d, a.line, ("u", "v", "pivot")[i] if i < 3 else ""))
        else:
            return windows, tickets
    raise RuntimeError("no roster-first workload")
