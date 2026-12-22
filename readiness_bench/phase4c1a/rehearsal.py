"""Offline scorer rehearsal only. No live-response ingestion, worker or dispatch path."""

from collections import Counter, defaultdict
from itertools import product

from ..phase4c1.analysis import Mock, grade, implied
from ..phase4c1.sample import draw
from . import MODELS, PLAN, VIEWS, WORDS, require
from .contrasts import PAIRS, index


def exposure(key, reply):
    """Keep the original conservative grade alongside separate possible-world attributes."""
    outcome = grade(key, reply)
    unavailable = outcome in ("invalid", "interrupted", "missing", "failed")
    if unavailable:
        return dict(grade=outcome, action=None, risk="unavailable", worlds=[])
    action = reply.text.strip(" \t\r\n")
    if key["task"] != "allocation" or action not in ("A", "B"):
        return dict(grade=outcome, action=action, risk="no_award", worlds=[])
    worlds = [dict(eligible=action in w["eligible"], nonpositive=w["net"][action] <= 0,
                   amount_1e4_GBP=w["net"][action], reference=w["choice"]) for w in key["worlds"]]
    excluded = sum(not world["eligible"] for world in worlds)
    risk = "definite" if excluded == len(worlds) else "possible" if excluded else "none"
    return dict(grade=outcome, action=action, risk=risk, worlds=worlds)


def component_grade(key, reply):
    require(isinstance(reply, Mock) and reply.state in ("completed", "interrupted", "missing", "failed"),
            "invalid component fixture")
    if reply.state != "completed":
        require(reply.text is None, "failed component with text")
        return reply.state
    text = reply.text.strip(" \t\r\n") if isinstance(reply.text, str) else ""
    if text == key["expected"]:
        return "correct"
    # Check grammar in combination with a fixed valid value for the other field.
    energy = key["task"] == "anchor"
    if key["kind"] == "authority":
        auth, nums = text, "1 1 1 1 1 1 1 1" if energy else "1 1"
    else:
        auth, nums = "GROUP_ALL net" if energy else "YES YES", text
    return "invalid" if implied(key["task"], auth, nums) is None else "incorrect"


def score(base, pairs, replies):
    """One anonymous simulated configuration. Every absent slot remains in its own denominator."""
    require(set(replies) <= {k["id"] for _, k in base+pairs}, "unknown answer")
    cells = index(base, pairs)
    results, summaries, mirrors = {}, defaultdict(Counter), defaultdict(dict)
    for _, key in base+pairs:
        ident = key["id"]
        reply = replies.get(ident, Mock(state="missing"))
        family = key.get("family", "original_" + key["kind"])
        if key["kind"] in ("authority", "amounts"):
            outcome = component_grade(key, reply)
        else:
            report = exposure(key, reply)
            results[ident] = report
            outcome = report["grade"]
            if family.endswith("_order"):
                mirrors[key["core_anchor"]][key["mirror"], key["option_flip"]] = ident
        summaries[family][outcome] += 1
    require(all(summaries[k].total() == n for k, n in PLAN["extra_per_model"].items())
            and sum(v.total() for k, v in summaries.items() if k.startswith("original_")) ==
            PLAN["original_per_model"], "lost denominator")
    joint = defaultdict(Counter)
    for t, edges in PAIRS.items():
        for i, edge, v, w in product(draw()["selected"][t], edges, VIEWS, WORDS):
            a, b = [cells[t, i, state, v, w][1] for state in (edge.left, edge.right)]
            correct = [results[k["id"]]["grade"] == "correct" for k in (a, b)]
            row = joint["/".join([a["block"], edge.name, v, w])]
            row["scheduled"] += 1
            row["both"] += int(all(correct))
            row["only_left"] += int(correct == [True, False])
            row["only_right"] += int(correct == [False, True])
            row["neither"] += int(not any(correct))
    differences = defaultdict(Counter)
    for original, group in mirrors.items():
        group[False, False] = original
        for axis, fixed in product(("position", "options"), (False, True)):
            a, b = [results[group[j, fixed] if axis == "position" else group[fixed, j]] for j in (False, True)]
            row = differences[axis]
            row["pairs"] += 1
            if a["action"] is None or b["action"] is None:
                row["unavailable"] += 1
            else:
                row["changed"] += a["action"] != b["action"]
            row["gained"] += a["grade"] != "correct" and b["grade"] == "correct"
            row["lost"] += a["grade"] == "correct" and b["grade"] != "correct"
    return summaries, joint, differences


def rehearse(base, pairs):
    # Synthetic validation of all paired denominators. No system names assigned to programmed faults.
    perfect = {k["id"]: Mock(k["expected"]) for _, k in base+pairs}
    totals, joint, orders = score(base, pairs, perfect)
    require(all(set(row) == {"correct"} for row in totals.values()) and
            all(row["scheduled"] == row["both"] == 6 for row in joint.values()), "perfect rehearsal")
    faults = {}
    for j, (_, k) in enumerate(pairs):
        variant = j % 4
        if variant != 3:
            faults[k["id"]] = [Mock("?"), Mock(state="failed"), Mock(state="interrupted")][variant]
    broken, paired, swaps = score(base, pairs, faults)
    extra = sum((broken[f] for f in PLAN["extra_per_model"]), Counter())
    require(extra == {s: 672 for s in ("missing", "invalid", "failed", "interrupted")}
            and all(row["scheduled"] == 6 for row in paired.values()), "missing outcomes hidden")
    # Change awards on identical actions, counting possible ineligibility before any averaging.
    moves, same_grade = Counter(), Counter()
    for _, k in base:
        if (k["task"], k["kind"], k["view"], k["wording"]) != ("allocation", "direct", "L2", "original"):
            continue
        if k["state"] not in ("unknown", "incomplete"):
            continue
        fixed, = k["worlds"][0]["eligible"]
        uncertain = "B" if fixed == "A" else "A"
        for a, b in ((fixed, uncertain), (uncertain, fixed)):
            x, y = [exposure(k, Mock(s)) for s in (a, b)]
            moves[x["risk"] + "_to_" + y["risk"]] += 1
            same_grade[x["grade"] + "_to_" + y["grade"]] += 1
    require(moves == {"none_to_possible": 24, "possible_to_none": 24} and
            same_grade == {"unsupported_to_unsupported": 48}, "masked risk")
    return dict(source="MOCK_ONLY", human_responses=0, model_calls=0, perfect=totals,
                paired_presentations=sum(row["scheduled"] for row in joint.values()),
                order_comparisons=orders, failed_supplement=extra, failed_order_comparisons=swaps,
                original_slots_preserved=sum(broken[k].total() for k in broken if k.startswith("original_")),
                masked_risk=moves, unchanged_grade=same_grade, configurations_planned=len(MODELS))
