"""Compile physical source truth, independent of the public evidence reader."""

from dataclasses import dataclass, replace

from ..phase4a.domain import FLIP, LINES, RULES, Evidence, World
from ..phase4a.generate import present
from ..phase4a.render import Display
from .generate import PLAN, STATES, Site, physical, project
from .reference import Result


@dataclass(frozen=True)
class Item:
    task: str
    state: str
    variant: str
    data: Evidence
    display: Display
    reverse: bool
    source: Result


def source(state: str, worlds: tuple[World, ...]) -> Result:
    if state in STATES[:4]:
        return Result(state.upper(), (worlds[int(state.endswith("normal"))],))
    return Result("PLANT_CONFLICT" if state.startswith("plant_conflict") else state.upper(), worlds)


def altered(item: Item, site: Site, variant: str) -> Item:
    data, style, reverse, truth = item.data, item.display, item.reverse, item.source
    state = item.state
    if variant == "transfer":
        data = replace(data, assignments=site.later)
        truth = source(state, site.physical(True))
    elif variant == "reinterpret":
        # Identical record bytes and identifiers. Only the two inclusion definitions change.
        flip = dict(zip(RULES, RULES[::-1]))
        data = replace(data, notices=tuple(n._replace(rule=flip[n.rule]) for n in data.notices))
        style = replace(style, names=style.names[::-1])
        reverse = not reverse
        truth = source("group_normal" if state == "group_all" else "group_all", site.physical())
    elif variant == "catalogue":
        reverse = not reverse
    elif variant == "position":
        return replace(item, variant=variant)
    elif variant == "named":
        style = replace(style, names=RULES)
    elif variant == "aliases":
        style = replace(style, names=style.names[::-1])
    elif variant == "options":
        style = replace(style, order=style.order[1:]+style.order[:1])
    elif variant == "lower":
        style = replace(style, lower=True)
    elif variant in ("rows", "notices", "entity"):
        data = present(data, variant)
        if variant == "entity":
            truth = Result(truth.authority, tuple(
                World(w.rule, w.b_kg, w.b_kwh, w.a_kg, w.a_kwh, FLIP[w.choice]) for w in truth.worlds))
    else:
        raise ValueError("unrecognised control")
    return replace(item, variant=variant, data=data, display=style, reverse=reverse, source=truth)


# Explicit hand targets in (kWh, kg) per line. None means no production run.
# Include a half-Wh round-up and different rates that display the same rounded number.
BOUNDARIES = (
    ((200, 200), (200, 200), "EQUAL EQUAL TIE"),
    ((200, 200), (199, 200), "EQUAL BELOW A"),
    ((200, 200), (201, 200), "EQUAL ABOVE B"),
    ((199, 200), (201, 200), "BELOW ABOVE B"),
    ((4000, 4001), (4001, 4000), "BELOW ABOVE B"),
    ((201, 400), (402, 800), "BELOW BELOW TIE"),
    ((301, 200), (602, 400), "ABOVE ABOVE TIE"),
    (None, (200, 200), "UNDEFINED EQUAL UNDEFINED"),
    ((199, 200), None, "BELOW UNDEFINED UNDEFINED"),
    (None, None, "UNDEFINED UNDEFINED UNDEFINED"),
    ((210, 200), (200, 200), "ABOVE EQUAL A"),
    ((190, 200), (200, 200), "BELOW EQUAL B"),
)


def boundary(site: Site, index: int) -> Item:
    a, b, hand = BOUNDARIES[index]
    f = project(site, "plant_normal" if index % 2 else "group_normal")
    rows = list(f.runs)
    for line, totals in zip(LINES, (a, b), strict=True):
        indices = [j for j, r in enumerate(rows) if site.lines[j] == line and r.status == "production"]
        for pos, k in enumerate(indices):
            if totals is None:
                rows[k] = rows[k]._replace(status="changeover")
            else:
                e, kg = totals
                n = len(indices)
                rows[k] = rows[k]._replace(kwh=e*(pos+1)//n-e*pos//n,
                                          kg=kg*(pos+1)//n-kg*pos//n)
    data = replace(f, runs=tuple(rows))
    w = physical(site.lines, data.runs)[1]
    if (w.a_kwh, w.a_kg, w.b_kwh, w.b_kg, w.choice) != (*(a or (0, 0)), *(b or (0, 0)), hand.split()[2]):
        raise ValueError("boundary fixture drift")
    truth = Result("PLANT_NORMAL" if index % 2 else "GROUP_NORMAL", (w,))
    return Item("threshold", f"boundary_{index+1}", "boundary", data, site.style, site.reverse_rules, truth)


def items(site: Site):
    worlds = site.physical()
    for state in STATES:
        base = Item("action", state, "base", project(site, state), site.style,
                    site.reverse_rules, source(state, worlds))
        yield base
        yield replace(base, display=replace(site.style, steps=True))
        if state in STATES[:2]:
            for variant in ("transfer", "reinterpret"):
                yield altered(base, site, variant)
        if site.controls:
            for variant in PLAN["controls"]:
                yield altered(base, site, variant)
        yield replace(base, task="authority")
        if state in STATES[:4]:
            for task in ("metric", "threshold"):
                yield replace(base, task=task)
    if site.number <= len(BOUNDARIES):
        item = boundary(site, site.number-1)
        yield item
        yield replace(item, task="metric")


def expected(item: Item):
    """Use physical truth for the private key, including a separate rounding implementation."""
    if item.task == "authority":
        return item.source.authority
    if item.task == "action":
        winners = {w.choice for w in item.source.worlds}
        if not winners <= set(LINES):
            raise ValueError("no ranking defined")
        if len(winners) != 1:
            return "INSUFFICIENT"
        winner = winners.pop()
        return FLIP[winner] if item.display.lower else winner
    [w] = item.source.worlds
    pairs = ((w.a_kwh, w.a_kg), (w.b_kwh, w.b_kg))
    if item.task == "metric":
        rounded = [None if not kg else (2000*e+kg)//(2*kg) for e, kg in pairs]
        return [w.a_kwh, w.a_kg, w.b_kwh, w.b_kg, *rounded]
    if item.task != "threshold":
        raise ValueError("unknown probe")
    if item.variant == "boundary":
        return BOUNDARIES[int(item.state.split("_")[1])-1][2]
    diffs = [e-kg*PLAN["threshold_kwh_per_kg"] for e, kg in pairs]
    return " ".join([*("ABOVE" if d > 0 else "BELOW" if d < 0 else "EQUAL" for d in diffs), w.choice])
