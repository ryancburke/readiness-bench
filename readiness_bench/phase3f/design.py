"""Diagnostic tasks, decision controls and balanced policy aliases."""

from collections import defaultdict
from itertools import product
from random import Random

from ..comparison.sites import FLIP
from ..phase3d.design import EXTRA, RULES, SITES, VARIANTS

VERSION = "phase3f-v1"
SEED = 36001
MODELS = ("4b", "14b", "gemma")
KNOWN = RULES[:2]
TASKS = ("route", "totals", "single", "compact", "guided")
DUAL = TASKS[-2:]
CELLS = tuple((t, r) for t in TASKS for r in (RULES if t in DUAL else KNOWN))
BUDGET = len(CELLS) * (len(SITES) + len(EXTRA) * (len(VARIANTS) - 1))
TIME_LIMIT_S = 2700
CONTRASTS = (("totals", "single"), ("compact", "single"), ("compact", "guided"))

CONTROL = ("The two columns contain rates for the same month. Each row in the table "
           "describes one line and displays its rates under both possible rules.")
STEPS = ("If the rule is known, compare its column only. If unknown, compare both "
         "separately and choose a line only if both winners agree.")


def aliases(factories):
    """ALL column letter and first column letter, crossed within order and stratum."""
    groups = defaultdict(list)
    for site in factories:
        groups[site.order, site.stratum].append(site.slot)
    mapping = {}
    for (order, stratum), slots in sorted(groups.items()):
        letters = list(product("AB", repeat=2))
        Random(f"{SEED}/columns/{order}/{stratum}").shuffle(letters)
        mapping.update(zip(slots, letters, strict=True))
    return mapping


def column_layout(assignment, variant):
    all_id, first = assignment
    if variant == "entity":
        all_id, first = FLIP[all_id], FLIP[first]
    elif variant == "evidence":
        first = FLIP[first]
    return {"ALL": all_id, "NORMAL": FLIP[all_id]}, first
