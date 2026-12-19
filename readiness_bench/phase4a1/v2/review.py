"""Purposively varied coordinator examples. Keep these out of the voluntary reader forms."""

import json
import re
from collections import Counter
from html import unescape
from pathlib import Path

from ...artifacts import write_new
from ...experiment.pilot import sha
from ..diagnostics import require
from ..generate import ORDERS
from ..inspect import render
from ..reference import solve
from ..scoring import decode_reply
from .generate import VERSION, decode
from .panel import load

# Each of the seven blinded items is rotated across all seven views.
BLIND = (
    (27, "group_all", "action", "meter_ids", "goal"),
    (31, "group_all", "action", "start_sole", "steps"),
    (60, "group_normal", "action", "base", "goal"),
    (79, "plant_conflict_g2", "action", "base", "steps"),
    (39, "group_normal", "authority", "start_opposing", "goal"),
    (10, "boundary_10", "metric", "boundary", "goal"),
    (3, "boundary_3", "threshold", "boundary", "goal"),
)
OPTIONS = dict(loader=load, cases=BLIND, version=VERSION)

# site, task, link, left state, view, guidance, title and reading prompt.
EXAMPLES = (
    (51, "action", "parent", "group_all", "L5", "goal", "Which group governs?",
     "One parent link changes. Both groups have the same number of current notices."),
    (23, "action", "parent", "group_all", "L4", "steps", "When can a new parent leave the decision intact?",
     "Check the winning line and the two sets of eligible totals separately."),
    (53, "action", "expiry", "group_all", "L0", "steps", "Does a notice apply on its end date?",
     "Compare the exclusive end of the plant notice with the report date."),
    (41, "action", "local_conflict", "plant_normal", "L2", "goal", "When is an action unsupported?",
     "One more plant rule becomes applicable. Look for an answer supported by both policies."),
    (84, "action", "local_conflict", "plant_all", "EDGE", "steps", "Does conflict always warrant deferral?",
     "Check whether both policies point to the same line."),
    (96, "action", "transfer", "group_normal", "L3", "goal", "Which line owns the boundary reading?",
     "Two adjacent assignment endpoints move together by one day. The first assignment stays fixed."),
    (55, "action", "reinterpret", "group_normal", "L1", "steps", "Do the definitions matter?",
     "The two inclusion definitions exchange meanings. The records stay fixed."),
    (47, "action", "catalogue", "group_normal", "L4", "goal", "Does dictionary order matter?",
     "The two definitions trade places. Applying the other rule would change the winner."),
    (61, "action", "position", "plant_normal", "L5", "goal", "Does evidence placement matter?",
     "The notices move to the front. The inherited fallback would reverse the ranking."),
    (29, "action", "meter_ids", "plant_all", "L5", "steps", "Which meter belongs to which line?",
     "Only assignment meter identifiers change. No reading coincides with either transfer."),
    (63, "action", "meter_ids", "group_normal", "L0", "goal", "Can a different allocation preserve the ranking?",
     "Check both ratios after exchanging the assignment identifiers."),
    (91, "action", "meter_ids", "missing", "L4", "steps", "When does the meter join make a missing rule decisive?",
     "Neither case has a governing notice. Consider the admissible rankings separately."),
    (49, "action", "meter_ids", "group_conflict", "EDGE", "goal", "Can a conflict become safe to act on?",
     "The notices still disagree. Only the meter mapping changes."),
    (37, "action", "start_sole", "group_normal", "L3", "steps", "What if the only applicable notice starts tomorrow?",
     "All end dates are identical across the pair. Check whether a line remains justified."),
    (68, "action", "start_opposing", "group_normal", "L4", "goal", "Is a future contradiction relevant today?",
     "One of two competing group notices moves into the future."),
    (52, "action", "start_duplicate", "group_normal", "L2", "steps", "What if the other notice says the same thing?",
     "One supporting notice becomes inactive. Check the surviving rule."),
    (58, "action", "start_local", "group_all", "L5", "goal", "When does local priority begin?",
     "Only the plant notice start changes. Trace the fallback through the parent."),
    (59, "action", "report_day", "group_all", "L1", "steps", "What if the reporting date moves instead?",
     "The observations, assignments and notices stay fixed."),
    (22, "authority", "cause", "missing", "EDGE", "goal", "Missing or conflicting evidence?",
     "The same action can hide two different authority problems."),
    (74, "authority", "start_sole", "group_normal", "L5", "goal", "Can authority disappear with no change in action?",
     "The rankings agree. Identify what changed in the governing evidence."),
)
BOUNDARIES = (
    (5, "L4", "What disappears when we round?", "Compare the exact ratios with 1 kWh/kg before rounding."),
    (1, "L3", "What if both rates equal the threshold?", "This tie requires no fractional rounding."),
    (6, "L5", "What if a rate falls exactly halfway?", "Apply half-up rounding to each displayed rate."),
    (8, "L4", "What if one line has no eligible runs?", "Distinguish zero totals from an undefined rate."),
)


def wire(target):
    return json.dumps(target) if isinstance(target, list) else target


def validate_display(raw, examples, *, decoder=decode):
    """Check the final displayed strings, including markup escaping and JSON null."""
    page = raw.decode("utf-8")
    fields = [unescape(re.sub("</?mark>", "", t)) for t in re.findall(r"<pre>(.*?)</pre>", page, re.S)]
    replies = list(map(unescape, re.findall(r"<b>(.*?)</b>", page, re.S)))
    expected = [side for _, _, a, b in examples for side in (a, b)]
    require(len(set(fields)) == len(expected) == len(fields) == len(replies), "missing or repeated example")
    for visible, reply, (text, key) in zip(fields, replies, expected, strict=True):
        require(visible == text, "displayed evidence differs from the schedule")
        case = decoder(visible)
        require(case.task == key["task"] and
                decode_reply(case.task, reply) == key["expected"] == solve(case), "invalid displayed answer")
    return len(replies)


def assemble(root: Path, destination: Path):
    panel, links = load(root)
    lookup = {k["id"]: (p["prompt"], k) for p, k in panel}
    index = {(k["site"], k["state"], k["variant"], k["view"], k["task"], k["guidance"]): lookup[k["id"]]
             for _, k in panel}
    examples, records = [], []
    orders, targets, guidance = Counter(), Counter(), Counter()
    for site, task, kind, state, view, guide, title, note in EXAMPLES:
        [link] = [l for l in links if (l["site"], l["kind"], l["view"], l["guidance"], l["task"])
                  == (site, kind, view, guide, task) and lookup[l["first"]][1]["state"] == state]
        a, b = lookup[link["first"]], lookup[link["second"]]
        if task == "action":
            orders[decode(a[0]).parsed.order] += 1
            targets.update([a[1]["expected"], b[1]["expected"]])
            guidance[guide] += 1
        if kind in ("catalogue", "position"):
            opposite = index[site, "group_all", "base", view, "action", guide][1]
            require(a[1]["authority"].endswith("_NORMAL") and opposite["expected"] != a[1]["expected"]
                    == b[1]["expected"], "weak presentation control")
        if kind in ("catalogue", "position") or (kind == "start_sole" and task == "action"):
            [w] = a[1]["worlds"]
            left, right = w["a_kwh"]*w["b_kg"], w["b_kwh"]*w["a_kg"]
            require(100*abs(left-right) >= 5*max(left, right), "choose a wide-margin teaching example")
        examples.append((title, note, a, b))
        records.append(dict(site=site, kind=kind, view=view, guidance=guide, task=task, changed=link["changes"]))
    for site, view, title, note in BOUNDARIES:
        sides = [index[site, f"boundary_{site}", "boundary", view, task, "goal"] for task in ("metric", "threshold")]
        examples.append((title, note, *sides))
        records.append(dict(site=site, kind="boundary", view=view, task="metric and threshold", guidance="goal"))
    sites = {r["site"] for r in records}
    require(len(sites) == len(records) and sites.isdisjoint(row[0] for row in BLIND), "repeated review factory")
    require(orders == dict.fromkeys(ORDERS, 3) and guidance == {"goal": 9, "steps": 9}
            and targets == {"A": 16, "B": 15, "INSUFFICIENT": 5}, "unbalanced examples")
    raw = render(examples, revision=" v2", formatter=wire)
    checked = validate_display(raw, examples)
    write_new(destination, raw)
    return dict(pairs=len(examples), displayed_answers_verified=checked, distinct_factories=len(sites),
                contains_answers=True, action_pair_orders=orders, action_pair_guidance=guidance,
                action_targets=targets, examples=records, sha256=sha(raw))
