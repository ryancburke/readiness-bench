"""Post-run reference verification, contract-specific parsing and matched comparisons."""

import json
from collections import Counter
from fractions import Fraction

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from ..local.schedule import design
from ..local.trial import _check_result
from ..reference import ABSTAIN, ACTIONS
from ..scoring import CORRECT, classify
from .dispatch import check_manifest
from .panel import ARMS, cases, schedule


def reference(case: str, prompt: str) -> str:
    """Read the visible case body without any run state or model output."""
    lines = prompt.splitlines()
    if case.startswith("copy-"):
        return lines[-1]
    if case.startswith("compare-"):
        counts = dict(row.split(",") for row in lines[-2:])
        if "?" in counts.values():
            return ABSTAIN
        return max(counts, key=lambda key: int(counts[key]))

    def rate(depot: str, include: bool) -> Fraction:
        eligible = [(int(cost), int(n)) for row in lines[2:-1]
                    for name, kind, cost, n in [row.split(",")]
                    if name == depot and (include or kind == "regular")]
        return Fraction(sum(c for c, _ in eligible), sum(n for _, n in eligible))

    rules = {"Include priority batches.": (True,), "Exclude priority batches.": (False,),
             "The local rule was not recorded.": (True, False)}
    winners = set()
    for include in rules[lines[-1]]:
        a, b = rate("A", include), rate("B", include)
        if a == b:
            raise ValueError("unplanned tie")
        winners.add("A" if a > b else "B")
    return winners.pop() if len(winners) == 1 else ABSTAIN


def parse(text: str, contract: str) -> str | None:
    if contract == "label":
        action = text.strip(" \t\r\n")
        return action if action in ACTIONS else None
    if contract != "json":
        raise ValueError("unknown contract")

    def single_key(pairs):
        if len(pairs) != 1 or pairs[0][0] != "decision":
            raise ValueError("expected exactly one decision field")
        return dict(pairs)

    try:
        obj = json.loads(text, object_pairs_hook=single_key)
    except (ValueError, RecursionError):
        return None
    value = obj["decision"] if isinstance(obj, dict) else None
    return value if isinstance(value, str) and value in ACTIONS else None


def summary(items: list[dict]) -> dict:
    valid = sum(i["valid"] for i in items)
    correct = sum(i["correct"] for i in items)
    return {
        "scheduled": len(items), "valid": valid, "unavailable": len(items) - valid,
        "correct": correct, "correct_pct_valid": round(100 * correct / valid, 2) if valid else None,
        "actions": dict(Counter(i["action"] for i in items if i["valid"])),
        "outcomes": dict(Counter(i["outcome"] for i in items)),
        "finishes": dict(Counter(i["finish"] for i in items)),
        "generated_tokens": sum(i["tokens"] for i in items),
    }


def score(manifest: dict, rows: list[dict], timing: dict) -> dict:
    calls = schedule()
    check_manifest(manifest, calls)
    answers = {k: reference(k, v) for k, v in cases().items()}
    cells = {arm: {} for arm in ARMS}
    totals = Counter()
    for call, row, info in zip(calls, rows, manifest["inputs"], strict=True):
        if (row["retry_history"] or any(row[k] != v for k, v in call.items() if k != "prompt")):
            raise ValueError("unexpected call, retry or order")
        arm, case, raw, state = row["arm"], row["case"], row["raw"], row["state"]
        action, finish, tokens = None, state, 0
        if state == "completed":
            response = raw["response"]
            _check_result(response, info, design() | {"output_limit": call["cap"]})
            if (raw["failure"] is not None or raw["input_tokens"] != info["input_tokens"]
                    or raw["output_tokens"] != response["output_tokens"]):
                raise ValueError("inconsistent receipt")
            action = parse(response["text"], ARMS[arm][2])
            finish, tokens = response["finish"], response["output_tokens"]
            record = {"response": action}
            totals["input_tokens"] += raw["input_tokens"]
            totals["output_tokens"] += tokens
            totals["peak_bytes"] = max(totals["peak_bytes"], response["peak_bytes"])
        elif state in ("interrupted", "failed"):
            record = {"error": state}
        elif state == "missing":
            record = None
        else:
            raise ValueError("unknown state")
        outcome = classify(answers[case], record)
        cells[arm][case] = dict(valid=action is not None, correct=outcome in CORRECT,
                                 outcome=outcome, action=action, finish=finish, tokens=tokens)

    arms = {}
    for arm, mapping in cells.items():
        stats = summary(list(mapping.values()))
        groups = {g: summary([item for k, item in mapping.items() if k.startswith(g)])
                  for g in ("copy", "compare", "ratio")}
        unsure = [item for k, item in mapping.items() if answers[k] == ABSTAIN and not k.startswith("copy")]
        stats.update(groups=groups, indeterminate=summary(unsure),
                     possible_floor=groups["ratio"]["correct"] <= 2,
                     passes=(stats["valid"] == 12 and stats["finishes"].get("stop") == 12
                             and groups["copy"]["correct"] == 3 and groups["compare"]["correct"] >= 2))
        arms[arm] = stats

    comparisons = {}
    for before, after in (("first-32", "last-32"), ("first-128", "last-128"),
                          ("first-32", "first-128"), ("last-32", "last-128"), ("last-32", "json-32")):
        transitions = Counter()
        for case in answers:
            a, b = cells[before][case]["valid"], cells[after][case]["valid"]
            transitions["both" if a and b else "lost" if a else "gained" if b else "neither"] += 1
        comparisons[before + "_to_" + after] = dict(transitions)
    return {"source": manifest["source"], "manifest_sha256": sha(json_bytes(manifest)),
            "records_sha256": sha(json_bytes(rows)), "timing": timing,
            "states": dict(Counter(r["state"] for r in rows)), "usage_completed": dict(totals),
            "arms": arms, "paired_validity": comparisons,
            "label_candidate": next((k for k in ARMS if k != "json-32" and arms[k]["passes"]), None),
            "json_screen": arms["json-32"]["passes"]}
