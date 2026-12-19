"""Assemble the matched panel and enforce the stopping rule separately for each generator."""

from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from ..comparison.sites import ORDERS
from ..phase4a.domain import FLIP, LINES
from ..phase4a1 import panel
from ..phase4a1.diagnostics import require, validate_links
from ..phase4a1.generate import physical
from .cases import LINKS, METER, items
from .config import BLOCKS, PLAN, ROOT, STOP, VIEWS, block_for, decode
from .generate import sites


def band(w):
    a, b = w.a_kg*w.b_kwh, w.b_kg*w.a_kwh
    gap, high = 100*abs(a-b), max(a, b)
    if 0 < gap <= PLAN["near_max_pct"]*high:
        return "near"
    return "wide" if PLAN["wide_min_pct"]*high <= gap <= PLAN["wide_max_pct"]*high else "outside"


def design(factories):
    report = {}
    for block in BLOCKS:
        group = [s for s in factories if s.block == block]
        require(len(group) == STOP["factories_per_generator"], "wrong number of factories")
        cells, orders, changes, sizes, motion = (Counter() for _ in range(5))
        metrology = defaultdict(Counter)
        for site in group:
            data, original = site.base, site.physical()
            data.validate()
            winners = tuple(w.choice for w in original)
            bands = tuple(band(w) for w in original)
            require("/".join(bands) == site.near, "wrong margin stratum")
            cells[len(data.meters), winners, bands] += 1
            orders[site.style.order, winners] += 1
            sizes[len(data.meters)] += 1
            by_day = Counter()
            for m in data.meters:
                periods = sorted((a for a in data.assignments if a.meter == m), key=lambda a: a.start)
                changes[sum(a.line != b.line for a, b in zip(periods, periods[1:]))] += 1
                for a, b in zip(periods, periods[1:]):
                    by_day[b.start] += 1
                    motion["renewals" if a.line == b.line else "transfers"] += 1
            require(max(by_day.values()) >= 2 and len(by_day) >= 3, "missing joint or separate windows")
            require(all(other[0] == data.assignments[0] for other in
                        (site.later, site.exchanged, site.relabelled)), "changed first row")
            for kind, allocation in zip(METER, (site.switched, site.reissued, site.delayed), strict=True):
                shifted = physical(allocation, data.runs)
                pairs = list(zip(original, shifted, strict=True))
                stats = metrology[kind]
                stats["changed_factories"] += any(a.choice != b.choice for a, b in pairs)
                stats["stable_factories"] += any(a.choice == b.choice for a, b in pairs)
                stats["wide_reversals"] += any(a.choice != b.choice and band(a) == "wide"
                    and 100*abs(b.a_kg*b.b_kwh-b.b_kg*b.a_kwh) >= 5*max(b.a_kg*b.b_kwh, b.b_kg*b.a_kwh)
                    for a, b in pairs)
        outcomes = list(product(LINES, repeat=2))
        margins = list(product(("near", "wide"), repeat=2))
        require(cells == dict.fromkeys(product(PLAN["meter_counts"], outcomes, margins), 1)
                and orders == dict.fromkeys(product(ORDERS, outcomes), 2), "unbalanced block")
        require(set(changes) == {0, 1, 2} and min(motion.values()) > 0, "missing movement type")
        for kind, c in metrology.items():
            require(c["changed_factories"] >= STOP["minimum_moving_sites"]
                    and c["stable_factories"] >= STOP["minimum_stable_sites"]
                    and (kind == "transfer" or c["wide_reversals"] >= STOP["minimum_clear_moving_sites"]),
                    f"insufficient contrasts for {block} {kind}")
        report[block] = dict(factories=len(group), meters_per_factory=sizes, meters_by_moves=changes,
                             assignment_transitions=motion, crossed_cells=len(cells), by_intervention=metrology)
    return report


def lexical_edit(kind, left, right, day):
    delta = [(a, b) for a, b in zip(left.split(), right.split(), strict=True) if a != b]
    if kind == "meter_ids":
        require(len(delta) == 2 and delta[0] == delta[1][::-1] and
                all(x.startswith("M") for x in delta[0]), "nonisolated meter edit")
    elif kind == "later_line":
        require(len(delta) == 1 and set(delta[0]) == set(LINES), "nonisolated line edit")
    elif kind in ("local_agreement", "unbacked_rule", "plant_balanced", "inherited_balanced"):
        require(len(delta) == 2 and delta[0] == delta[1][::-1] and set(delta[0]) == {"RED", "BLUE"},
                "unbalanced label exchange")
    elif kind in ("plant_duplicate", "inherited_duplicate", "inherited_other"):
        require(len(delta) == 1 and set(delta[0]) == {"RED", "BLUE"}, "nonisolated label")
    elif kind.startswith("irrelevant"):
        require(delta == [(str(day+2), str(day))], "nonisolated unrelated start")
    else:
        require(delta == [(str(day), str(day+1))], "nonisolated date")


def contrasts(site, task, rows):
    if task in ("action", "authority"):
        yield from validate_links(rows, report=site.base.report)
    for state in PLAN["states"]:
        for kind, before, after in LINKS:
            if (state, before) not in rows or (state, after) not in rows:
                continue
            if before == "base" and after == "base":
                raise ValueError("self contrast")
            x, a = rows[state, before]
            y, b = rows[state, after]
            lexical_edit(kind, x, y, site.base.report)
            if kind.startswith("irrelevant") or kind == "start_duplicate":
                for field in ("authority", "worlds", "expected"):
                    require(a[field] == b[field], f"unrelated edit changed {field}")
            yield dict(kind=kind, first=a["id"], second=b["id"], changes=a["expected"] != b["expected"])


def coverage(links):
    groups = defaultdict(Counter)
    for l in links:
        groups[block_for(l["site"]), l["view"], l["guidance"], l["task"], l["kind"]][l["changes"]] += 1
    for block, view, guide in product(BLOCKS, VIEWS, PLAN["guidance"]):
        for kind, _, _ in LINKS:
            n = 96 if kind in (*METER, "local_agreement") else 48
            numbers = groups[block, view, guide, "action", kind]
            require(sum(numbers.values()) == n, f"missing {kind} controls")
            if kind in METER:
                require(min(numbers[True], numbers[False]) >= STOP["minimum_moving_sites"], "weak meter contrast")
                for task in ("metric", "threshold"):
                    require(sum(groups[block, view, "goal", task, kind].values()) == n, "missing meter probe")
            else:
                placebo = kind.startswith("irrelevant") or kind == "start_duplicate"
                require(numbers[True] == (0 if placebo else n//2), f"policy reversal count {kind}")
                require(placebo or numbers[True] >= STOP["minimum_policy_reversals"], "too few policy reversals")
                require(groups[block, view, "goal", "authority", kind] == {not placebo: n}, "policy label drift")


def build():
    return panel.assemble(sites(), PLAN, design, items, contrasts, decoder=decode,
                          additional_source=lambda s: dict(generator=s.block, report=s.base.report,
                              exchanged_lines=s.switched, reissued_lines=s.reissued),
                          audit_links=coverage)


def verify(root: Path, *, create=False):
    return panel.verify(root, create=create, builder=build, pins=ROOT)


def load(root: Path):
    return panel.load(root, pins=ROOT)
