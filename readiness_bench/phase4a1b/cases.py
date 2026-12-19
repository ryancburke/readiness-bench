"""Matched interventions with authority specified by construction. No solver in key generation."""

from dataclasses import replace

from ..phase4a.domain import RULES
from ..phase4a1.cases import Item, items as core_items, source
from ..phase4a1.generate import STATES, physical
from .generate import Factory

OPPOSITE = dict(zip(RULES, RULES[::-1]))
METER = ("meter_ids", "later_line", "transfer")


def policies(site: Factory, base: Item):
    """Emit extra cases once, then ask for both actions and independent authority labels."""
    f, state = base.data, base.state
    day = f.report
    local = [n for n in f.notices if n.scope == "P1"]
    focus = site.focus
    opposite = OPPOSITE[focus]
    plant, fallback = "plant_"+opposite.lower(), "group_"+focus.lower()

    def changed(variant, target, *updates, report=None):
        rows = {n.id: n for n in updates}
        data = replace(f, notices=tuple(rows.get(n.id, n) for n in f.notices),
                       report=day if report is None else report)
        return replace(base, variant=variant, data=data, source=source(target, site.physical()))

    def reverse_labels(rows):
        return [n._replace(rule=OPPOSITE[n.rule]) for n in rows]

    if state in ("plant_all", "plant_normal"):
        agree = "plant_normal" if state == "plant_all" else "plant_all"
        yield changed("local_agree", agree, *reverse_labels(local))
    elif state == "missing":
        rows = [n._replace(end=day+1) if n.rule == opposite else n for n in local]
        yield changed("local_alone", plant, *rows)
        yield changed("local_alone_flip", "plant_"+focus.lower(), *reverse_labels(rows))
    elif state == "plant_conflict_g1":
        label = site.duplicate_local
        [second] = [n for n in local if n.rule != label]
        dormant = next(n for n in f.notices if n.start > day and n.rule == label)
        replacement = second._replace(rule=label)
        for name, updates in (("local_duplicate", (replacement,)),
                              ("local_balanced", (replacement, dormant._replace(rule=second.rule)))):
            yield changed(name, "plant_"+label.lower(), *updates)
    elif state == fallback:
        here = [n for n in f.notices if n.scope == f.parent]
        other = next(n for n in f.notices if n.scope not in ("P1", f.parent) and n.start > day)
        sole = next(n for n in here if n.start == day)
        yield changed("sole_future", "missing", sole._replace(start=day+1))
        # Equal priorities and identical times. Only the second active rule
        # distinguishes duplication from conflict. Cross irrelevant timing.
        first, second = here
        first = first._replace(start=day-3)
        for name, rule in (("dup", focus), ("opp", opposite)):
            current = second._replace(start=day, rule=rule)
            target = fallback if name == "dup" else "group_conflict"
            yield changed(name+"_now", target, first, current)
            yield changed(name+"_future", fallback, first, current._replace(start=day+1))
            yield changed(name+"_other", target, first, current, other._replace(start=day))
            if name == "opp":
                yield changed("opp_balanced", target, first, current, other._replace(rule=focus))
        active = next(n for n in local if n.rule == opposite)._replace(start=day, end=31)
        future = active._replace(start=day+1)
        yield changed("local_now", plant, active)
        yield changed("local_future", fallback, future)
        yield changed("report_day", plant, future, report=day+1)


def items(site: Factory):
    for item in core_items(site):
        yield item
        if item.task != "action" or item.display.steps:
            continue
        if item.variant in ("transfer", "reinterpret"):
            yield replace(item, display=replace(item.display, steps=True))
        if item.variant != "base":
            continue
        if item.state in STATES[:2]:
            for name, moves, lines in (("meter_ids", site.exchanged, site.switched),
                                       ("later_line", site.relabelled, site.reissued)):
                twin = replace(item, variant=name, data=replace(item.data, assignments=moves),
                               source=source(item.state, physical(lines, site.base.runs)))
                yield twin
                yield replace(twin, display=replace(twin.display, steps=True))
                for task in ("metric", "threshold"):
                    yield replace(twin, task=task)
        for twin in policies(site, item):
            yield twin
            yield replace(twin, display=replace(twin.display, steps=True))
            yield replace(twin, task="authority")


# Within a state, designate the pairs before reading any target responses.
# The same label may occur in multiple states, such as the two local rules.
LINKS = (
    ("meter_ids", "base", "meter_ids"),
    ("later_line", "base", "later_line"),
    ("local_agreement", "base", "local_agree"),
    ("local_without_parent", "base", "local_alone"),
    ("unbacked_rule", "local_alone", "local_alone_flip"),
    ("plant_duplicate", "local_duplicate", "base"),
    ("plant_balanced", "local_balanced", "base"),
    ("start_sole", "base", "sole_future"),
    ("start_duplicate", "dup_now", "dup_future"),
    ("start_opposing", "opp_now", "opp_future"),
    ("inherited_duplicate", "dup_now", "opp_now"),
    ("inherited_other", "dup_other", "opp_other"),
    ("inherited_balanced", "dup_now", "opp_balanced"),
    ("irrelevant_duplicate", "dup_now", "dup_other"),
    ("irrelevant_conflict", "opp_now", "opp_other"),
    ("start_local", "local_now", "local_future"),
    ("report_day", "local_future", "report_day"),
)
