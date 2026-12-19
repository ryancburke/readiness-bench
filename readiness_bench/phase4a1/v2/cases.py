"""V2 interventions. Assign the authority from the construction, before parsing any text."""

from collections import Counter
from dataclasses import replace

from ..cases import Item, items as original_items, source
from ..diagnostics import design as base_design, require, validate_links as core_links
from ..generate import STATES, physical
from .generate import OTHER, PLAN, Factory


def starts(site: Factory, base: Item):
    """Shift just one group notice's inclusive start. Also test local precedence and report day."""
    f = base.data
    day = f.report
    opposing = site.profile == "opposing"
    [changed] = [n for n in f.notices if n.scope == f.parent and n.start == day+int(opposing)]
    notices = tuple(n._replace(start=day+int(not opposing)) if n == changed else n for n in f.notices)
    state = {"sole": "missing", "opposing": "group_conflict", "duplicate": base.state}[site.profile]
    yield replace(base, variant="start_"+site.profile, data=replace(f, notices=notices),
                  source=source(state, site.physical()))
    if base.state == "group_"+site.local_rule.lower():
        return
    # Compare one current plant override with its future twin. Keep other
    # notices' applicability constant as the reporting date advances one day.
    notices = tuple(n._replace(start=day+2) if n.scope != "P1" and n.start == day+1 else n
                    for n in f.notices)
    [local] = [n for n in notices if n.scope == "P1" and n.rule == site.local_rule]
    override = source("plant_"+site.local_rule.lower(), site.physical())
    for delta, name in enumerate(("local_active", "local_future")):
        rows = tuple(n._replace(start=day+delta, end=31) if n == local else n for n in notices)
        data = replace(f, notices=rows)
        yield replace(base, variant=name, data=data, source=base.source if delta else override)
        if delta:
            yield replace(base, variant="report_day", data=replace(data, report=day+1), source=override)


def items(site: Factory):
    swapped = physical(site.exchanged, site.base.runs)
    for item in original_items(site):
        yield item
        if item.variant in ("transfer", "reinterpret"):
            yield replace(item, display=replace(item.display, steps=True))
        if item.variant != "base":
            continue
        if item.task != "authority":
            moves = tuple(a._replace(meter=OTHER[a.meter]) for a in item.data.assignments)
            yield replace(item, variant="meter_ids", data=replace(item.data, assignments=moves),
                          source=source(item.state, swapped))
        if item.task in ("action", "authority") and item.state in STATES[:2]:
            yield from starts(site, item)


def isolated(kind, text_a, text_b, day):
    """Require the exact lexical edit in every view, even on stable controls."""
    a, b = text_a.split(), text_b.split()
    differences = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
    if kind == "meter_ids":
        require(Counter(differences) == {("M7", "M8"): 2, ("M8", "M7"): 2},
                "expected four assignment ID changes")
    else:
        require(differences == [(str(day), str(day+1))], "expected one date change")


def validate_links(site, task, rows):
    if task in ("action", "authority"):
        yield from core_links(rows, report=site.base.report, delay=site.delay)
    for (state, variant), (text, key) in rows.items():
        if variant not in PLAN["extra_contrasts"] and variant != "local_future":
            continue
        other = {"local_future": "local_active", "report_day": "local_future"}.get(variant, "base")
        kind = "start_local" if variant == "local_future" else variant
        first, left = rows[state, other]
        if variant == "start_opposing":
            first, left, text, key = text, key, first, left
        isolated(kind, first, text, site.base.report)
        yield dict(kind=kind, first=left["id"], second=key["id"], changes=left["expected"] != key["expected"])


def design(sites):
    result = base_design(sites)
    counts, dates, profiles, split, swapped = (Counter() for _ in range(5))
    for site in sites:
        f = site.base
        dates[f.report] += 1
        profiles[site.profile] += 1
        days = {r.day for r in f.runs}
        transitions = {a.meter: a.start for a in f.assignments if a.start > 1}
        require(len(days) == 6 and len(set(transitions.values())) == 2, "calendar drift")
        boundary = site.delay == 1
        require(boundary == bool(days.intersection(transitions.values())), "unexpected boundary reading")
        counts["intentional_boundary" if boundary else "no_boundary_reading"] += 1
        interior, anchors = 0, 0
        for meter, t in transitions.items():
            observations = [r for r in f.runs if r.meter == meter]
            latest = max(r.day for r in observations if r.status == "production")
            anchors += latest == t
            interior += min(r.day for r in observations) < t < max(r.day for r in observations)
        split[sum(r.meter == "M7" for r in f.runs)] += 1
        counts["both_meters_straddle_transfer"] += interior == 2 and not boundary
        counts["no_last_production_match"] += anchors == 0
        counts["multiple_readings_one_interval"] += any(
            sum(a.meter == r.meter and a.start <= r.day < a.end for r in f.runs) >= 2 for a in f.assignments)
        outcomes = [a.choice != b.choice for a, b in zip(site.physical(), physical(site.exchanged, f.runs), strict=True)]
        swapped[sum(outcomes)] += 1
        require(site.lines != site.exchanged, "no meter intervention")
    require(dates == dict.fromkeys(PLAN["report_days"], 32) and profiles == dict.fromkeys(PLAN["notice_profiles"], 32)
            and counts["intentional_boundary"] == PLAN["boundary_sites"]
            and counts["no_last_production_match"] >= 72 and counts["both_meters_straddle_transfer"] > 0
            and set(split) == set(range(1, 6)) and all(swapped[k] >= 8 for k in range(3)),
            "insufficient temporal variation or meter contrast")
    result.update(calendar=counts, base_report_days=dates, notice_profiles=profiles,
                  readings_on_M7=split, factories_by_number_of_meter_policy_flips=swapped)
    return result
