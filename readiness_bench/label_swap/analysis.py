"""Independent references and physical choices, available only to the scorer."""

from collections import Counter

from ..artifacts import json_bytes
from ..calibration.analysis import parse, reference
from ..calibration.panel import DIRECTIVES
from ..experiment.pilot import sha
from ..local.schedule import design
from ..local.trial import _check_result
from ..reference import ABSTAIN, ALL, EXCLUDE, Run, Site, expected_action, verified_reference
from ..scoring import CORRECT, classify
from .dispatch import validate
from .panel import BATCHES, FLIP, render, schedule


def targets() -> dict:
    answers = {}
    for case, (policy, rows) in BATCHES.items():
        # Reuse the two ratio-of-sums oracles. Parcels are the denominator,
        # USD the numerator and priority batches the optional group.
        runs = tuple(Run(d, {"regular": "N", "priority": "C"}[kind], n, usd)
                     for d, kind, usd, n in rows)
        rule = {"include": ALL, "exclude": EXCLUDE, "unknown": None}[policy]
        # A missing rule must give the same justified action for either private assignment.
        assignments = (rule,) if rule else (ALL, EXCLUDE)
        outcomes = {expected_action(verified_reference(Site(runs, p)), rule) for p in assignments}
        if len(outcomes) != 1:
            raise ValueError("answer depends on hidden assignment")
        base = outcomes.pop()
        for swapped in (False, True):
            expected = FLIP.get(base, base) if swapped else base
            text = render(case, swapped).removesuffix("\n" + DIRECTIVES["label"])
            if reference("ratio", text) != expected:
                raise ValueError(f"visible evidence disagrees for {case}")
            answers[case, swapped] = expected
    for swapped in (False, True):
        if Counter(answers[c, swapped] for c in BATCHES) != {"A": 2, "B": 2, ABSTAIN: 2}:
            raise ValueError("unbalanced targets")
    return answers


def paired(actions: dict, answers: dict) -> dict:
    pairs, decisive, ambiguous = {}, [], []
    for case in BATCHES:
        left, right = actions[case, False], actions[case, True]
        expected = [answers[case, False], answers[case, True]]
        both_correct = [left, right] == expected
        if expected[0] == ABSTAIN:
            ambiguous.extend((left, right))
            consistent = None
        else:
            decisive.extend((left, right))
            consistent = left in FLIP and right == FLIP[left]
        pairs[case] = {"expected": expected, "actions": [left, right], "both_correct": both_correct,
                       "swapped_choice_in_original_labels": FLIP.get(right, right),
                       "physically_consistent": consistent}
    switches = [p for p in pairs.values() if p["physically_consistent"]]
    flags = []
    if None in decisive + ambiguous:
        flags.append("unavailable")
    if len(set(decisive)) == 1 and decisive[0] in FLIP:
        flags.append("constant_letter_on_decisive")
    if len(switches) < 3:
        flags.append("fewer_than_three_consistent")
    return {
        "pairs": pairs, "review_triggers": flags,
        "decisive": {"calls": len(decisive), "pairs": len(decisive) // 2,
                     "consistent": len(switches),
                     "both_correct": sum(p["both_correct"] for p in switches),
                     "both_wrong": sum(not p["both_correct"] for p in switches),
                     "choices": dict(Counter(x for x in decisive if x is not None))},
        "ambiguous": {"calls": len(ambiguous), "pairs": len(ambiguous) // 2,
                      "both_abstain": sum(p["both_correct"] for p in pairs.values()
                                          if p["physically_consistent"] is None),
                      "unsupported": sum(a in FLIP for a in ambiguous),
                      "unavailable": ambiguous.count(None)},
    }


def score(manifest: dict, rows: list[dict], timing: dict) -> dict:
    calls, spec, answers = schedule(), design(), targets()
    validate(manifest, calls)
    actions, outcomes, finishes, usage = {}, Counter(), Counter(), Counter()
    for c, row, info in zip(calls, rows, manifest["inputs"], strict=True):
        if row["retry_history"] or any(row[k] != v for k, v in c.items() if k != "prompt"):
            raise ValueError("wrong pairing, order or retry")
        key = (c["case"], c["swapped"])
        raw, state = row["raw"], row["state"]
        action = None
        if state == "completed":
            result = raw["response"]
            _check_result(result, info, spec)
            if (raw["failure"] is not None or raw["input_tokens"] != info["input_tokens"]
                    or raw["output_tokens"] != result["output_tokens"]):
                raise ValueError("inconsistent receipt")
            action = parse(result["text"], "label")
            record = {"response": action}
            finishes[result["finish"]] += 1
            usage["input_tokens"] += raw["input_tokens"]
            usage["output_tokens"] += raw["output_tokens"]
            usage["peak_bytes"] = max(usage["peak_bytes"], result["peak_bytes"])
        elif state in ("interrupted", "failed"):
            record = {"error": state}
        elif state == "missing":
            record = None
        else:
            raise ValueError("unknown attempt state")
        actions[key] = action
        outcomes[classify(answers[key], record)] += 1

    first = {(c["case"], c["swapped"]): c["prompt"].splitlines()[2][0] for c in calls}
    controls = {}
    for name, guesses in (("constant_A", dict.fromkeys(answers, "A")),
                          ("constant_B", dict.fromkeys(answers, "B")), ("first_row", first)):
        controls[name] = {"correct": sum(guesses[k] == answers[k] for k in answers),
                          "agreement": sum(guesses[k] == actions[k] for k in answers),
                          "consistent": paired(guesses, answers)["decisive"]["consistent"]}
    return {"source": manifest["source"], "manifest_sha256": sha(json_bytes(manifest)),
            "records_sha256": sha(json_bytes(rows)), "timing": timing, "usage_completed": dict(usage),
            "scheduled": len(rows), "valid": sum(a is not None for a in actions.values()),
            "correct": sum(outcomes[k] for k in CORRECT),
            "decisive_correct": outcomes["correct_choice"], "outcomes": dict(outcomes),
            "states": dict(Counter(r["state"] for r in rows)), "finishes": dict(finishes),
            "controls": controls, **paired(actions, answers)}
