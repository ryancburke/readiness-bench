"""Blockwise falsification checks. All counts describe programs on exposed synthetic cases."""

from collections import Counter, defaultdict
from dataclasses import replace
from itertools import product

from ..artifacts import json_bytes
from ..phase4a1.diagnostics import require
from ..phase4a1.reference import check, solve
from ..phase4a1.v2 import guards as old
from ..phase4a1.v2 import panel as v2
from ..phase4a1.v2.generate import OTHER, decode as earlier_decode
from ..scoring import CORRECT, classify
from .config import BLOCKS, PLAN, STOP, VIEWS, block_for, decode
from .shortcuts import predict, reduced

ADDITIONAL = {
    "meter_ids": ("partial_roster", "reduced"),
    "later_line": ("partial_roster", "always_switch", "reduced"),
    "local_agreement": ("count_policy", "reduced"),
    "unbacked_rule": ("count_policy", "reduced"),
    "plant_duplicate": ("count_policy", "reduced"),
    "plant_balanced": ("count_policy", "reduced"),
    "inherited_duplicate": ("count_policy", "reduced"),
    "inherited_other": ("count_policy", "reduced"),
    "inherited_balanced": ("count_policy", "reduced"),
    "irrelevant_duplicate": ("count_policy",),
    "irrelevant_conflict": ("count_policy",),
}
LEGACY = set(old.ARITHMETIC).union(*old.GUARDS.values())
TARGETS = {kind: old.GUARDS.get(kind, ()) + ADDITIONAL.get(kind, ()) +
           (old.ARITHMETIC if kind == "parent" else ()) for kind in sorted(old.GUARDS.keys() | ADDITIONAL.keys())}


def predecessor(root):
    """Run the exact two-meter method, including simultaneous cases, before generalizing."""
    panel, links = v2.load(root)
    require(json_bytes(old.audit(panel, links), pretty=True) == (v2.PROOF/"guards.json").read_bytes(),
            "legacy 28-method checks failed")
    counts, matches, sync = Counter(), Counter(), Counter()
    by_id = {}
    for msg, key in panel:
        case = earlier_decode(msg["prompt"])
        f = case.parsed.facts
        result = reduced(f)
        guess = old.answer(result, case.task, case.parsed.lower)
        counts[case.task] += 1
        matches[case.task] += guess == key["expected"]
        by_id[msg["id"]] = guess == key["expected"]
        if (key["view"], key["guidance"], key["task"], key["variant"]) != ("L5", "goal", "action", "transfer"):
            continue
        if len({a.start for a in f.assignments if a.start > 1}) != 1:
            continue
        first = f.assignments[0]
        renewed = replace(f, assignments=tuple(a if (a.start == 1) == (first.start == 1)
                           else a._replace(meter=OTHER[a.meter]) for a in f.assignments))
        truth = check(renewed)
        alternate = old.answer(truth, "action", False)
        require(renewed.assignments[0] == first and reduced(renewed) == result and alternate in ("A", "B"),
                "invalid simultaneous renewal")
        sync["attempted"] += 1
        sync["wrong_line"] += alternate != guess
    joint = sum(by_id[l["first"]] and by_id[l["second"]] for l in links)
    require(counts == matches and sum(matches.values()) == 61320 and joint == 51744
            and sync == {"attempted": 34, "wrong_line": 17}, "v2 shortcut or renewal drift")
    return dict(predecessor="phase4a1-v2", legacy_faults=len(LEGACY), observed=counts,
                reproduced=matches, pairs=joint, synchronized_renewals=sync)


def enforce(kind, method, changes, c):
    require(c["pairs"] > 0, f"missing {kind} controls")
    if kind.startswith("irrelevant"):
        require(not changes and c["both_correct"] < c["pairs"] and c["same_prediction"] < c["pairs"],
                "irrelevant activity no longer exposes the count shortcut")
    elif changes:
        if method in (*old.ARITHMETIC, "equal_priority"):
            require(c["pairs"]-c["both_correct"] >= STOP["minimum_legacy_pair_failures"],
                    f"{method} escaped {kind}")
        else:
            require(c["both_correct"] <= STOP["maximum_blind_joint_hits"] and c["same_prediction"] == c["pairs"],
                    f"blind procedure escaped {kind} or saw the edit")
        if kind == "start_sole" and method == "end_only":
            require(c["unsupported_choice"] == c["pairs"], "lost unsafe sole-policy witness")


def audit(panel, links):
    predictions, expected = {}, {}
    actions, checked = defaultdict(Counter), Counter()
    for msg, key in panel:
        case = decode(msg["prompt"])
        p = case.parsed
        block = block_for(key["site"])
        require(solve(case) == key["expected"], "public reference mismatch")
        checked[block] += 1
        if case.task != "action":
            continue
        guesses = predict(p.facts, case.reversed_rules, p.lower, p.order)
        require(guesses["correct"] == key["expected"] and
                set(guesses.values()) <= {"A", "B", "INSUFFICIENT"}, "invalid guard answer")
        predictions[msg["id"]] = guesses
        expected[msg["id"]] = key["expected"]
        if p.view == "L5" and not p.steps and key["variant"] == "base":
            for name in ("partial_roster", "always_switch", "count_policy", "reduced", "correct"):
                actions[block, name][classify(key["expected"], {"response": guesses[name]})] += 1
    counts, sites = defaultdict(Counter), defaultdict(set)
    for link in links:
        kind = link["kind"]
        if link["task"] != "action" or kind not in TARGETS:
            continue
        a, b = link["first"], link["second"]
        for method in TARGETS[kind]:
            index = (block_for(link["site"]), kind, method, link["changes"], link["view"], link["guidance"])
            c = counts[index]
            sites[index].add(link["site"])
            c["factories"] = len(sites[index])
            x, y = predictions[a][method], predictions[b][method]
            c["pairs"] += 1
            c["both_correct"] += (x, y) == (expected[a], expected[b])
            c["same_prediction"] += x == y
            for i, guess in ((a, x), (b, y)):
                c[classify(expected[i], {"response": guess})] += 1
    require(len(LEGACY) >= STOP["minimum_legacy_methods"], "missing legacy method")
    result = {}
    for block in BLOCKS:
        strata, exposed = {}, set()
        for kind, methods in TARGETS.items():
            for method in methods:
                stable_only = kind.startswith("irrelevant") or kind == "start_duplicate"
                for changed in ((False,) if stable_only else (True, False)):
                    label = ".".join((kind, method, "changed" if changed else "stable"))
                    for view, guide in product(VIEWS, PLAN["guidance"]):
                        c = counts[block, kind, method, changed, view, guide]
                        enforce(kind, method, changed, c)
                        require(strata.setdefault(label, c) == c, "inconsistent across views or guidance")
                    if changed:
                        exposed.add(method)
        require(LEGACY <= exposed and len(exposed) >= len(LEGACY)+4, "incomplete fault coverage")
        base = {}
        for (builder, name), c in actions.items():
            if builder == block:
                base[name] = dict(c, exact=sum(c[k] for k in CORRECT), scheduled=sum(c.values()))
        result[block] = dict(prompts_checked=checked[block], faults_exposed=sorted(exposed),
                             base_actions_per_view=base, pairs_per_view_and_guidance=strata)
    return dict(purpose="deterministic structural checks only", blocks=result, legacy_methods=len(LEGACY),
                models_invoked=0, human_responses=0, checked_views=VIEWS, guidance=PLAN["guidance"])
