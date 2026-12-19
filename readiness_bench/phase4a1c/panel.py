"""Compile matched cases, checking the literal public edits and denominators."""

from collections import Counter
from itertools import product
from pathlib import Path

from ..phase4a1 import panel
from ..phase4a1.diagnostics import require
from ..phase4a1b import panel as previous
from ..phase4a1b.generate import sites
from .cases import CONTEXTS, EXPIRY, HISTORIES, OTHER_METERS, items, paths
from .config import BLOCKS, PLAN, ROOT, STOP, VIEWS, block_for, decode

SQUARE = (("middle", "base", "middle"), ("final", "base", "final"),
          ("middle_after_final", "final", "both"), ("final_after_middle", "middle", "both"))
NUMERIC = (("round_reverse", "round_low", "round_high"),
           ("round_low_tie", "round_low", "round_equal"),
           ("round_tie_high", "round_equal", "round_high"))


def definitions():
    """Comparison, first and second variant, states per site, edit type, expected invariance."""
    for group, states in CONTEXTS.items():
        for name, first, second in SQUARE:
            yield group+"_"+name, first, second, states, "line", False
        if group != "group":
            for name in OTHER_METERS:
                yield group+"_"+name, "base", name, states, name, False
    for name, states, first, both in (("local", CONTEXTS["plant"], "base", "local_agree"),
                                      ("alone", ("missing",), "local_alone", "local_alone_flip")):
        yield name+"_active", first, "active_only", states, "label", False
        yield name+"_expired", first, "expired_only", states, "label", True
        yield name+"_active_after_expired", "expired_only", both, states, "label", False
        yield name+"_expired_after_active", "active_only", both, states, "label", True
    yield "local_compensated", "base", "active_balanced", CONTEXTS["plant"], "swap", False
    # The inherited notice contrasts only exist under the factory's focal rule.
    groups = CONTEXTS["group"]
    for name, anchor in EXPIRY.items():
        for pair, first, second, edit in (("past", "past", "today", "past"),
                                          ("expiry", "today", "tomorrow", "end"),
                                          ("long", "tomorrow", None, "long")):
            yield name+"_"+pair, name+"_"+first, name+"_"+second if second else anchor, groups, edit, (
                pair != "expiry" or name == "duplicate")
    for group, inactive in (("dup", "dup_dormant"), ("opp", "opp_balanced")):
        yield "other_"+group+"_label", group+"_now", inactive, groups, "label", True
        yield "other_"+group+"_date", inactive, group+"_disagree", groups, "other", True
        yield "other_"+group+"_current", group+"_other", group+"_disagree", groups, "label", True


LINKS = tuple(definitions())
OVERRIDES = tuple("override_"+variant for variant in HISTORIES)
KINDS = tuple(name for name, *_ in LINKS)+OVERRIDES


def lexical(edit, x, y, day):
    delta = [(a, b) for a, b in zip(x.split(), y.split(), strict=True) if a != b]
    if edit in ("line", "reissue", "exchange", "label", "swap"):
        name = {"exchange": "meter_ids", "label": "plant_duplicate", "swap": "plant_balanced"}.get(
            edit, "later_line")
        previous.lexical_edit(name, x, y, day)
    elif edit in ("delay", "round"):
        count = 2 if edit == "delay" else 1
        require(len(delta) == count and len(set(delta)) == 1 and
                int(delta[0][1])-int(delta[0][0]) in ((1,) if edit == "delay" else (1, 2)), "bad scalar edit")
    else:
        pair = {"past": (day-1, day), "end": (day, day+1), "long": (day+1, 31), "other": (day+2, day)}
        require(delta == [tuple(map(str, pair[edit]))], "bad date edit")


def contrasts(site, task, rows):
    yield from previous.contrasts(site, task, rows)

    def edge(name, left, right, edit, inert):
        x, a = rows[left]
        y, b = rows[right]
        lexical(edit, x, y, site.base.report)
        if inert:
            require(all(a[k] == b[k] for k in ("worlds", "authority", "expected")), f"material placebo {name}")
        if edit in ("line", "reissue", "exchange", "delay"):
            require(a["authority"] == b["authority"], "meter edit changed policy")
        if edit == "round":
            x1, x2 = a["expected"], b["expected"]
            if task == "metric":
                require(x1[4:] == x2[4:] and x1[4] == x1[5] in PLAN["rounding"]["wh"], "display drift")
            else:
                p, q = x1.split(), x2.split()
                require(p[:2] == q[:2] and p[0] == p[1] in ("ABOVE", "BELOW") and
                        (set((p[2], q[2])) == {"A", "B"} if name == "round_reverse"
                         else "TIE" in (p[2], q[2])), "wrong exact bands")
        yield dict(kind=name, first=a["id"], second=b["id"], changes=a["expected"] != b["expected"])

    for name, first, second, states, edit, inert in LINKS:
        for state in states:
            a, b = (state, first), (state, second)
            if a in rows and b in rows:
                yield from edge(name, a, b, edit, inert)
    if task == "action":
        for variant in HISTORIES:
            for a, b in zip(CONTEXTS["group"], reversed(CONTEXTS["plant"]), strict=True):
                yield from edge("override_"+variant, (a, variant), (b, variant), "end", False)
    if task in ("metric", "threshold"):
        for state in (*CONTEXTS["group"], *CONTEXTS["plant"]):
            if (state, "round_low") in rows:
                for name, a, b in NUMERIC:
                    yield from edge(name, (state, a), (state, b), "round", False)


def coverage(links):
    previous.coverage(links)
    counts = Counter((block_for(l["site"]), l["view"], l["guidance"], l["task"], l["kind"]) for l in links)
    n = STOP["factories_per_generator"]
    for block, view in product(BLOCKS, VIEWS):
        def demand(task, name, expected):
            for guide in (PLAN["guidance"] if task == "action" else ("goal",)):
                require(counts[block, view, guide, task, name] == expected, f"incomplete {task} {name}")
        for name, _, _, states, edit, _ in LINKS:
            number = n*len(states) if name.startswith(("group_", "plant_", "local_")) else n
            demand("action", name, number)
            if name.startswith("group_"):
                demand("metric", name, number)
                demand("threshold", name, number)
            elif edit not in ("line", *OTHER_METERS):
                demand("authority", name, number)
        for name in OVERRIDES:
            demand("action", name, n*2)
        for name, _, _ in NUMERIC:
            for task in ("metric", "threshold"):
                demand(task, name, PLAN["rounding"]["per_block"])


def physical_source(s):
    return dict(generator=s.block, report=s.base.report, exchanged_lines=s.switched,
                reissued_lines=s.reissued, three_intervals={name: lines for name, _, lines in paths(s)})


def build():
    return panel.assemble(sites(), PLAN, previous.design, items, contrasts, decoder=decode,
                          additional_source=physical_source, audit_links=coverage)


def verify(root: Path, *, create=False):
    return panel.verify(root, create=create, builder=build, pins=ROOT)


def load(root: Path):
    return panel.load(root, pins=ROOT)
