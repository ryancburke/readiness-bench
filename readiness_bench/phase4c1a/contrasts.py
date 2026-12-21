"""Declared within-unit comparisons. Labels are evaluator-only design metadata."""

from collections import Counter
from dataclasses import dataclass
from itertools import product

from ..phase4c1.sample import draw
from . import BASE, PLAN, TASKS, VIEWS, WORDS, require


@dataclass(frozen=True)
class Pair:
    mechanism: str
    left: str
    right: str
    field: str
    count: int = 1

    @property
    def name(self):
        return self.left + "/" + self.right


ENERGY = tuple(edge for rule in ("all", "normal") for edge in (
    Pair("certification", "group_"+rule, "late_"+rule, "Revision.published"),
    Pair("certification", "group_"+rule, "sham_"+rule, "Revision.basis"),
    Pair("authority", "plant_"+rule, "window_"+rule, "Notice.end"),
    Pair("authority", "window_"+rule, "future_"+rule, "Notice.start"),
)) + (
    Pair("missing", "group_all", "missing", "Notice.end", 2),
    Pair("conflict", "group_all", "conflict", "Notice.end", 2),
)
ALLOCATION = (
    Pair("identity", "covered", "switch", "path", 2),
    Pair("identity", "covered", "preserve", "path", 2),
    Pair("installation", "covered", "lose_high", "Link.end"),
    Pair("installation", "covered", "lose_low", "Link.end"),
    Pair("installation", "lead", "lead_loss", "Link.end"),
    Pair("tariff", "covered", "tariff", "Tariff.published"),
    Pair("tariff", "covered", "late_tariff", "Tariff.published"),
    Pair("pending", "unknown", "pending_other", "path", 2),
    Pair("pending", "unknown", "pending_backup", "Contract.end"),
    Pair("pending", "robust", "robust_backup", "Contract.end"),
    Pair("incomplete", "incomplete", "incomplete_other", "path", 2),
    Pair("incomplete", "incomplete", "incomplete_backup", "Contract.end"),
    Pair("incomplete", "covered", "incomplete_other", "multi"),
    Pair("value", "covered", "tie", "Site.downtime"),
    Pair("value", "covered", "loss_high", "Site.downtime"),
    Pair("value", "covered", "loss_low", "Site.downtime"),
)
PAIRS = {"anchor": ENERGY, "allocation": ALLOCATION}


def index(base, supplement):
    """Include the frozen anchors once. Exclude every order manipulation and component from this analysis."""
    cells = {}
    for message, k in base + supplement:
        if k["kind"] != "direct" or k.get("family", "direct") != "direct":
            continue
        key = k["task"], k["site"], k["state"], k["view"], k["wording"]
        require(key not in cells and k["id"] == message["id"], "duplicate or mismatched direct action")
        cells[key] = (message["prompt"], k)
    expected = {(t, i, s, v, w) for t in TASKS for i, s, v, w in product(
        draw()["selected"][t], BASE["states"][t]+PLAN["added"][t], VIEWS, WORDS)}
    require(cells.keys() == expected, "incomplete direct cells")
    return cells


def edits(edge, left, right, block):
    """Require the named table edit and no hidden simultaneous changes, including in row order."""
    table = "Route" if block == "direct" else "Bridge"
    field = table + (".class" if block == "direct" else ".family") if edge.field == "path" else edge.field
    require(left.keys() == right.keys(), "changed tables")
    if field == "multi":
        changed = {t for t in left if left[t] != right[t]}
        require(changed == {table, "Contract", "Register"} and len(left["Contract"]) == len(right["Contract"])+1,
                "unexpected multi-table comparison")
        return
    diffs = [(t+"."+c, a[c], b[c]) for t in left for a, b in zip(left[t], right[t], strict=True)
             for c in a if a[c] != b[c]]
    wanted = Counter({field: edge.count})
    if edge.mechanism in ("missing", "conflict"):
        # The archived unresolved cases inherit the membership boundary of group NORMAL.
        wanted.update(["Membership.start", "Membership.end"])
    require(Counter(f for f, _, _ in diffs) == wanted, "unexpected edit " + edge.name)
    if edge.field == "path":
        require(Counter(x for _, x, _ in diffs) == Counter(y for _, _, y in diffs), "path counts changed")


def gate(blocks):
    """Return all construction failures together. Never enable generation."""
    limits = PLAN["gate"]
    problems = []
    for task in TASKS:
        for block, mechanism in product(BASE["blocks"][task], sorted({e.mechanism for e in PAIRS[task]})):
            name = block + "/" + mechanism
            row = blocks.get(name)
            if not row or row.get("units") != 6:
                problems.append(name + "/incomplete")
                continue
            for metric in ("decisive", "stable", "joint_misses"):
                if row.get(metric, 0) < limits["block_min_" + metric]:
                    problems.append(name + "/" + metric)
    return dict(construction="hold" if problems else "named_checks_passed", problems=problems,
                inference_authorized=False, generation_budget=0)
