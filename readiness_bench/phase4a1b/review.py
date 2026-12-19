"""Purposively varied coordinator examples. Disjoint reader rotations carry no keys."""

from collections import Counter

from ..artifacts import write_new
from ..experiment.pilot import sha
from ..phase4a1.diagnostics import require
from ..phase4a1.generate import ORDERS
from ..phase4a1.inspect import render
from ..phase4a1.v2.review import validate_display, wire
from .config import BLOCKS, VERSION, block_for, decode
from .panel import load

BLIND = (
    (13, "group_all", "action", "meter_ids", "goal"),
    (18, "plant_all", "action", "local_agree", "steps"),
    (53, "missing", "action", "local_alone", "goal"),
    (70, "group_normal", "action", "later_line", "steps"),
    (78, "plant_conflict_g1", "authority", "local_balanced", "goal"),
    (85, "group_normal", "metric", "meter_ids", "goal"),
    (6, "boundary_6", "threshold", "boundary", "goal"),
)
OPTIONS = dict(loader=load, cases=BLIND, version=VERSION)

# Fixed teaching examples. Neither a sample of enterprise frequencies nor a test split.
ACTIONS = (
    (20, "meter_ids", "group_normal", "L5", "steps", "Which meter owns the later interval?",
     "Only two later meter identifiers exchange places. Read the first assignment on both sides."),
    (61, "meter_ids", "group_normal", "L0", "goal", "Does a new mapping always change the winner?",
     "Use the legend for production and compare both physical allocations."),
    (93, "later_line", "group_normal", "L4", "goal", "Renewal or transfer?",
     "One later line changes, with the same meter, window and readings."),
    (41, "later_line", "group_all", "L3", "steps", "What changes below the decision?",
     "The line assignment changes. Compare the new totals even if the answer survives."),
    (69, "transfer", "group_all", "L1", "steps", "Which interval includes the boundary?",
     "The adjacent endpoints of an independent transfer move together by one day."),
    (24, "local_agreement", "plant_normal", "L5", "goal", "Does the local rule agree with its parent?",
     "The active and expired plant records exchange rules. All notice dates stay fixed."),
    (58, "local_agreement", "plant_all", "L2", "steps", "Can a governing rule change without a reversal?",
     "Distinguish the rule in force from the line selected."),
    (80, "local_without_parent", "missing", "L4", "goal", "Can the plant act without an inherited rule?",
     "One local notice becomes active. No rule is available from the parent."),
    (21, "unbacked_rule", "missing", "EDGE", "goal", "What does the local notice actually say?",
     "With no parent rule, the plant labels exchange places."),
    (72, "plant_balanced", "plant_conflict_g1", "L0", "steps", "Do two local notices conflict?",
     "An inactive rule label also changes, preserving overall label counts."),
    (40, "plant_duplicate", "plant_conflict_g1", "L2", "goal", "Does disagreement always force review?",
     "One local rule changes. Check whether the candidate rankings agree."),
    (29, "inherited_duplicate", "group_all", "L4", "steps", "Do the inherited notices mean the same thing?",
     "The second rule changes at the same scope. Dates and the first rule stay fixed."),
    (84, "inherited_balanced", "group_all", "L1", "goal", "Can label counts reveal disagreement?",
     "A second edit to a dormant notice keeps the distribution of rule labels fixed."),
    (82, "irrelevant_duplicate", "group_normal", "L5", "steps", "Does a different group have standing?",
     "Only the start date of a notice at the unrelated group changes."),
    (35, "irrelevant_conflict", "group_normal", "EDGE", "goal", "Can an unrelated notice resolve a conflict?",
     "Check the parent link before counting applicable rules."),
    (26, "start_sole", "group_normal", "L3", "steps", "What if the only applicable rule starts tomorrow?",
     "One start date moves into the future. Compare the admissible rankings."),
    (73, "start_opposing", "group_normal", "L4", "steps", "When does the disagreement begin?",
     "Only the opposing notice moves into the future."),
    (19, "report_day", "group_all", "L5", "goal", "What if the clock advances instead?",
     "The report day moves. No observation or notice changes."),
)
PROBES = (
    ("authority", 75, "plant_duplicate", "plant_conflict_g1", "L5", "Distinguish local authority from action"),
    ("authority", 47, "inherited_other", "group_normal", "L3", "Resolve group authority with unrelated notices"),
    ("metric", 68, "later_line", "group_all", "L1", "Trace a one-line edit through the totals"),
    ("metric", 86, "meter_ids", "group_normal", "L4", "Calculate the effect of exchanging later meter IDs"),
)


def assemble(root, destination):
    panel, links = load(root)
    lookup = {k["id"]: (p["prompt"], k) for p, k in panel}
    index = {(l["site"], l["kind"], lookup[l["first"]][1]["state"], l["view"], l["guidance"], l["task"]): l
             for l in links}
    examples, records = [], []
    orders, targets, guides = Counter(), Counter(), Counter()
    selected = [("action", *row) for row in ACTIONS]
    selected.extend((task, n, kind, state, view, "goal", title, "Use only the requested response format.")
                    for task, n, kind, state, view, title in PROBES)
    for task, n, kind, state, view, guide, title, note in selected:
        link = index[n, kind, state, view, guide, task]
        left, right = (lookup[link[k]] for k in ("first", "second"))
        meters = len(decode(left[0]).parsed.facts.meters)
        if task == "action":
            orders[decode(left[0]).parsed.order] += 1
            targets.update([left[1]["expected"], right[1]["expected"]])
            guides[guide] += 1
            if link["changes"]:
                for w in left[1]["worlds"]+right[1]["worlds"]:
                    a, b = w["a_kg"]*w["b_kwh"], w["b_kg"]*w["a_kwh"]
                    require(100*abs(a-b) >= 5*max(a, b), "close arithmetic in decisive teaching example")
        examples.append((title, f"{block_for(n).replace('_', ' ').capitalize()} · {meters} meters. "+note, left, right))
        records.append(dict(site=n, kind=kind, task=task, guidance=guide, view=view, changed=link["changes"]))
    for n, title, note in ((5, "Rounded equality", "Compare exact rates before rounding."),
                           (8, "An empty eligible line", "Distinguish an undefined rate from zero.")):
        sides = [next((p["prompt"], k) for p, k in panel if k["site"] == n and k["view"] == "L4"
                      and k["variant"] == "boundary" and k["task"] == task) for task in ("metric", "threshold")]
        examples.append((title, note, *sides))
        records.append(dict(site=n, kind="boundary", task="metric and threshold", view="L4", guidance="goal"))
    sites = {r["site"] for r in records}
    require(len(sites) == 24 and sites.isdisjoint(row[0] for row in BLIND)
            and Counter(map(block_for, sites)) == dict.fromkeys(BLOCKS, 12), "review allocation")
    require(orders == dict.fromkeys(ORDERS, 3) and guides == {"goal": 9, "steps": 9}
            and targets == {"A": 14, "B": 14, "INSUFFICIENT": 8}, "review imbalance")
    raw = render(examples, revision="b", formatter=wire)
    count = validate_display(raw, examples, decoder=decode)
    write_new(destination, raw)
    return dict(pairs=len(records), examples=records, displayed_answers_verified=count, contains_answers=True,
                orders=orders, guidance=guides, action_targets=targets, sha256=sha(raw))
