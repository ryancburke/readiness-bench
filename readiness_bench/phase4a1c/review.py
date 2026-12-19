"""Purposively selected, clear coordinator examples and separate blinded clarity checks."""

from collections import Counter

from ..artifacts import write_new
from ..comparison.sites import ORDERS
from ..experiment.pilot import sha
from ..phase4a1.diagnostics import require
from ..phase4a1.inspect import render
from ..phase4a1.v2.review import validate_display, wire
from .config import BLOCKS, VERSION, block_for, decode
from .guards import clear
from .panel import load

BLIND = (
    (28, "group_normal", "action", "middle", "goal"),
    (74, "plant_all", "action", "active_only", "steps"),
    (44, "group_all", "action", "sole_today", "goal"),
    (89, "group_conflict", "action", "final", "steps"),
    (60, "group_normal", "authority", "conflict_tomorrow", "goal"),
    (55, "group_all", "metric", "both", "goal"),
    (15, "plant_all", "threshold", "round_equal", "goal"),
)
OPTIONS = dict(loader=load, cases=BLIND, version=VERSION)

# 18 action pairs with every admissible gap at least 5%, then six component checks.
CASES = (
    (4, "group_middle", "group_all", "L5", "steps", "What if the middle assignment is a renewal?",
     "Follow the readings in the middle interval. The first and last destinations stay fixed."),
    (61, "group_final", "group_normal", "L0", "goal", "Does the meter return to its original line?",
     "Change only the last destination. Use the legend and the production records."),
    (82, "group_middle_after_final", "group_normal", "L4", "goal", "Does an edited allocation always reverse the ranking?",
     "Compare the middle windows when the last line already differs from the original history."),
    (35, "plant_final", "plant_all", "L3", "steps", "Which rule applies after a reassignment?",
     "The plant override stays in force as the final destination changes."),
    (50, "missing_middle", "missing", "L1", "steps", "Can a meter change make a decision unsupported?",
     "There is no current rule. Compare both admissible rankings on each side."),
    (21, "conflict_final", "group_conflict", "L5", "goal", "Can a conflict still support a decision?",
     "Only the last line changes. The governing notices still disagree."),
    (65, "local_active", "plant_all", "L2", "steps", "Read the current plant notice",
     "The expired label stays fixed. Only the current plant label changes."),
    (94, "local_expired", "plant_normal", "L4", "goal", "Does an expired label have any effect?",
     "The current label stays fixed. Only the expired plant label changes."),
    (25, "local_compensated", "plant_normal", "EDGE", "goal", "Do total label counts suffice?",
     "A future parent notice offsets the current plant edit. The expired plant label stays fixed."),
    (80, "alone_active", "missing", "L0", "steps", "Can the plant govern alone?",
     "The plant rule changes while its parent has no active notice."),
    (29, "sole_expiry", "group_all", "L2", "goal", "When does the only inherited rule expire?",
     "One end date moves from the report day to the following day. Ends are exclusive."),
    (24, "conflict_expiry", "group_normal", "L4", "steps", "Does the second rule resolve or create a conflict?",
     "The same two notices have different overlap at the reporting boundary."),
    (69, "duplicate_expiry", "group_all", "L1", "goal", "Does a second matching rule matter?",
     "Only one of two matching notices changes its expiry."),
    (81, "other_dup_date", "group_normal", "L5", "steps", "A different group now disagrees",
     "The actual parent has duplicate rules. Check whose notices changed."),
    (26, "other_opp_date", "group_normal", "EDGE", "goal", "Can another group resolve this conflict?",
     "The actual parent has conflicting rules. A new disagreement appears elsewhere."),
    (19, "sole_past", "group_all", "L3", "steps", "Yesterday or today?",
     "Compare an end just before the report day with one exactly on it."),
    (84, "plant_exchange", "plant_normal", "L4", "steps", "Two later meter IDs under an override",
     "The readings and policy stay fixed. Identify the owner of each later interval."),
    (30, "override_middle", "group_all", "L5", "goal", "Does an override matter on a renewed meter?",
     "Keep the edited meter history fixed. One plant notice becomes current."),
    (53, "alone_expired_after_active", "missing", "L5", "goal", "Identify authority without a parent rule",
     "The two cases differ only in an expired plant label."),
    (17, "conflict_expiry", "group_normal", "L3", "goal", "Identify authority at the end date",
     "Classify the highest applicable scope, independent of the action."),
    (93, "group_final", "group_all", "L1", "goal", "Follow a reading through both totals",
     "Check conservation across the plant and round each rate only at the end."),
    (1, "round_reverse", "group_all", "L4", "goal", "Can equal displayed rates conceal different totals?",
     "Compare both sets of integer totals as well as the rounded rates."),
    (58, "round_reverse", "plant_normal", "L4", "goal", "Two rates above the threshold",
     "Rank the exact rates even when the displayed Wh/kg values coincide."),
    (6, "round_reverse", "group_normal", "L5", "goal", "Two rates below the threshold",
     "Check the unrounded order. Both lines remain on the same side of one kWh/kg."),
)


def assemble(root, destination):
    panel, links = load(root)
    lookup = {k["id"]: (p["prompt"], k) for p, k in panel}
    index = {(l["site"], l["kind"], lookup[l["first"]][1]["state"], l["view"], l["guidance"], l["task"]): l
             for l in links}
    examples, records = [], []
    orders, targets, guides = Counter(), Counter(), Counter()
    for i, (n, kind, state, view, guide, title, note) in enumerate(CASES):
        task = ("action", "authority", "metric", "threshold")[0 if i < 18 else 1+(i-18)//2]
        link = index[n, kind, state, view, guide, task]
        left, right = (lookup[link[k]] for k in ("first", "second"))
        parsed = decode(left[0]).parsed
        if task == "action":
            orders[parsed.order] += 1
            targets.update([left[1]["expected"], right[1]["expected"]])
            guides[guide] += 1
            require(clear(left[1], right[1]), "close action example")
        subtitle = f"{block_for(n).replace('_', ' ').capitalize()} · {len(parsed.facts.meters)} meters. "+note
        examples.append((title, subtitle, left, right))
        records.append(dict(site=n, kind=kind, task=task, guidance=guide, view=view, changed=link["changes"]))
    sites = {r["site"] for r in records}
    require(len(sites) == 24 and sites.isdisjoint(row[0] for row in BLIND)
            and Counter(map(block_for, sites)) == dict.fromkeys(BLOCKS, 12), "review allocation")
    require(orders == dict.fromkeys(ORDERS, 3) and guides == {"goal": 9, "steps": 9}
            and targets == {"A": 14, "B": 14, "INSUFFICIENT": 8}, "review imbalance")
    raw = render(examples, revision="c", formatter=wire)
    count = validate_display(raw, examples, decoder=decode)
    write_new(destination, raw)
    return dict(pairs=len(records), examples=records, displayed_answers_verified=count, contains_answers=True,
                orders=orders, guidance=guides, action_targets=targets, sha256=sha(raw))
