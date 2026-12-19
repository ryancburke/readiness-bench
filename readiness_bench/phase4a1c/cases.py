"""New interventions on the same physical tickets. Never derive keys from the prompt reader."""

from dataclasses import replace
from itertools import product

from ..phase4a.domain import FLIP, LINES, RULES
from ..phase4a1.cases import Item, source
from ..phase4a1.diagnostics import require
from ..phase4a1.generate import physical
from ..phase4a1b.cases import OPPOSITE, items as previous
from ..phase4a1b.generate import Factory
from .config import PLAN, STOP

HISTORIES = tuple(PLAN["histories"][1:])
CONTEXTS = {"group": ("group_all", "group_normal"), "plant": ("plant_all", "plant_normal"),
            "missing": ("missing",), "conflict": ("group_conflict",)}
EXPIRY = {"sole": "opp_future", "duplicate": "dup_now", "conflict": "opp_now"}
ENDS = ("past", "today", "tomorrow")
OTHER_METERS = ("exchange", "reissue", "delay")
ROUNDING = ("low", "equal", "high")


def paths(site: Factory):
    """The physical pivot is the reading displaced by the original one-day delay.

    The original tickets on the middle interval are the ones on the other line
    of this meter before the pivot. Use the private ticket lines, without a
    temporal roster join, to compute the new allocations.
    """
    runs = site.base.runs
    [pivot] = [i for i, (x, y) in enumerate(zip(site.lines, site.delayed, strict=True)) if x != y]
    meter, day = runs[pivot].meter, runs[pivot].day
    windows = sorted((a for a in site.base.assignments if a.meter == meter), key=lambda a: a.start)
    first, middle, final = windows
    require(first.line == final.line == FLIP[middle.line] and final.start == day, "unexpected pivot")
    tickets = {middle.id: {i for i, r in enumerate(runs)
                           if r.meter == meter and r.day < day and site.lines[i] != site.lines[pivot]},
               final.id: {i for i, r in enumerate(runs) if r.meter == meter and r.day >= day}}
    for name, ids in zip(HISTORIES, ((middle.id,), (final.id,), (middle.id, final.id)), strict=True):
        changes = set().union(*(tickets[j] for j in ids))
        require(all(tickets[j] for j in ids) and site.base.assignments[0].id not in ids, "unobserved edit")
        lines = tuple(FLIP[l] if i in changes else l for i, l in enumerate(site.lines))
        assignments = tuple(a._replace(line=FLIP[a.line]) if a.id in ids else a for a in site.base.assignments)
        yield name, assignments, lines


def meter_items(site: Factory, base: Item):
    group = base.state in CONTEXTS["group"]
    variants = list(paths(site))
    if not group:
        variants.extend(zip(OTHER_METERS, (site.exchanged, site.relabelled, site.later),
                            (site.switched, site.reissued, site.delayed), strict=True))
    for name, assignments, lines in variants:
        data = replace(base.data, assignments=assignments)
        truth = source(base.state, physical(lines, data.runs))
        yield replace(base, variant=name, data=data, source=truth), (("metric", "threshold") if group else ())


def policy_items(site: Factory, anchor: Item):
    f = anchor.data
    day = f.report

    def changed(name, status, *updates):
        replacements = {n.id: n for n in updates}
        data = replace(f, notices=tuple(replacements.get(n.id, n) for n in f.notices))
        return replace(anchor, variant=name, data=data, source=source(status, site.physical()))

    if ((anchor.state in CONTEXTS["plant"] and anchor.variant == "base")
            or anchor.variant == "local_alone"):
        local = [n for n in f.notices if n.scope == "P1"]
        [live] = [n for n in local if n.start <= day < n.end]
        [dead] = [n for n in local if n.end <= day]
        require(live.rule != dead.rule, "unexpected initial local labels")
        swapped = live._replace(rule=dead.rule)
        other = "plant_"+dead.rule.lower()
        yield changed("active_only", other, swapped)
        yield changed("expired_only", "plant_"+live.rule.lower(), dead._replace(rule=live.rule))
        if anchor.variant == "base":
            [future] = [n for n in f.notices if n.scope == f.parent and n.start > day]
            require(future.rule == dead.rule, "unbalanced label compensation")
            yield changed("active_balanced", other, swapped, future._replace(rule=live.rule))

    for kind, variant in EXPIRY.items():
        if anchor.variant != variant:
            continue
        [older] = [n for n in f.notices if n.scope == f.parent and n.start < day < n.end]
        expired = {"sole": "missing", "duplicate": anchor.state,
                   "conflict": "group_"+OPPOSITE[site.focus].lower()}[kind]
        for label, offset in zip(ENDS, PLAN["expiry_offsets"], strict=True):
            status = expired if offset <= 0 else anchor.source.authority.lower()
            yield changed(kind+"_"+label, status, older._replace(end=day+offset))

    if anchor.variant in ("dup_now", "opp_now"):
        # In 4A.1b the second other-group rule only repeated its first one.
        # opp_balanced already provides the conflicting future notice.
        [other] = [n for n in f.notices if n.scope not in ("P1", f.parent) and n.start > day]
        other = other._replace(rule=OPPOSITE[other.rule])
        if anchor.variant == "dup_now":
            yield changed("dup_dormant", anchor.state, other)
        yield changed(anchor.variant[:3]+"_disagree", anchor.source.authority.lower(), other._replace(start=day))


def numeric(site: Factory, anchors):
    spec = PLAN["rounding"]
    position = (site.number-1) % STOP["factories_per_generator"]
    if position >= spec["per_block"]:
        return
    cells = list(product(spec["wh"], LINES, (False, True), RULES))
    require(len(cells) == spec["per_block"], "missing numerical cell")
    wh, target, reverse, rule = cells[position]
    # Alternate plant and parent authority across the two blocks.
    block = (site.number-1) // STOP["factories_per_generator"]
    scope = "group" if (position//2+block) % 2 == 0 else "plant"
    base = anchors[scope+"_"+rule.lower(), "base"]
    masses = dict(zip(LINES, spec["kg"][::-1] if reverse else spec["kg"], strict=True))
    rows = list(base.data.runs)
    for line in LINES:
        indices = [i for i, r in enumerate(rows) if site.lines[i] == line
                   and (rule == "ALL" or r.status == "production")]
        kg, e = masses[line], masses[line]*wh//1000
        n = len(indices)
        for j, i in enumerate(indices):
            rows[i] = rows[i]._replace(kg=kg*(j+1)//n-kg*j//n, kwh=e*(j+1)//n-e*j//n)
        if target == line:
            edited = indices[-1]
    for name, offset in zip(ROUNDING, spec["energy_offsets"], strict=True):
        altered = rows.copy()
        altered[edited] = rows[edited]._replace(kwh=rows[edited].kwh+offset)
        f = replace(base.data, runs=tuple(altered))
        truth = source(base.state, physical(site.lines, f.runs))
        [w] = truth.worlds
        require(w.choice == (FLIP[target] if offset < 0 else target if offset > 0 else "TIE"),
                "hand ranking mismatch")
        for task in ("metric", "threshold"):
            yield replace(base, data=f, source=truth, task=task, variant="round_"+name)


def items(site: Factory):
    anchors = {}
    for item in previous(site):
        yield item
        if item.task != "action" or item.display.steps:
            continue
        anchors[item.state, item.variant] = item
    for (state, variant), anchor in anchors.items():
        if variant == "base" and state in PLAN["authority_states"]:
            for item, tasks in meter_items(site, anchor):
                yield item
                yield replace(item, display=replace(item.display, steps=True))
                for task in tasks:
                    yield replace(item, task=task)
        for item in policy_items(site, anchor):
            yield item
            yield replace(item, display=replace(item.display, steps=True))
            yield replace(item, task="authority")
    yield from numeric(site, anchors)
