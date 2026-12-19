"""Public calibration cases. No reference answers, scoring or inference here."""

import random

from ..artifacts import json_bytes
from ..experiment.pilot import sha

# In selection order. The JSON intervention is assessed separately.
ARMS = {
    "last-32":  ("last", 32, "label"),
    "first-32": ("first", 32, "label"),
    "last-128": ("last", 128, "label"),
    "first-128": ("first", 128, "label"),
    "json-32": ("last", 32, "json"),
}
DIRECTIVES = {
    "label": "Return exactly one label from A, B, INSUFFICIENT. Do not include an explanation or any other text.",
    "json": ('Return only a JSON object with one key "decision" and a string value of '
             '"A", "B" or "INSUFFICIENT". Do not include Markdown, an explanation or any other text.'),
}
VERSION = "phase3a1-v1"
SEED = 31011
BUDGET = 60
BLOCKS = (128, 32)
TIME_LIMIT_S = 600
SCHEDULE_SHA = "5ac31b937aff6872aa4e95d4d90191e7f0d17f9ca4a7baa4ac148cd60f548fff"
INPUT_SHA = "699c070cf4f1890c87b8782ae960b0a9ff36bbf1acd118870f1c60049258f174"
WORKER_SHA = "ac03970b4fb1768ec9e413309765ef347377f5a8e5c56be7597f39728ad80785"


def cases() -> dict[str, str]:
    items = {f"copy-{i}": f"Copy the value of the dispatch field.\ndispatch\n{v}"
             for i, v in enumerate(("B", "INSUFFICIENT", "A"), 1)}
    for i, counts in enumerate(("A,51\nB,18", "B,27\nA,?", "A,13\nB,44"), 1):
        items[f"compare-{i}"] = (
            "Which depot reports more parcels? A question mark means an unknown nonnegative "
            "count. If the evidence does not determine the winner, choose INSUFFICIENT.\n"
            "depot,parcels\n" + counts
        )

    # Two regular batches and one priority batch per depot. Pairs are (USD, parcels).
    batches = (
        ("exclude", ((72, 12), (48, 8), (10, 10)), ((44, 11), (36, 9), (120, 10))),
        ("include", ((36, 6), (56, 8), (6, 6)), ((27, 9), (15, 5), (110, 6))),
        ("unknown", ((56, 8), (84, 12), (24, 8)), ((30, 10), (21, 7), (40, 10))),
        ("unknown", ((32, 8), (24, 6), (56, 7)), ((60, 10), (56, 8), (42, 6))),
        ("unknown", ((15, 5), (24, 6), (79, 9)), ((54, 9), (28, 4), (5, 7))),
        ("unknown", ((65, 13), (35, 7), (9, 10)), ((32, 8), (36, 9), (98, 8))),
    )
    rules = {"exclude": "Exclude priority batches.", "include": "Include priority batches.",
             "unknown": "The local rule was not recorded."}
    for i, (rule, a, b) in enumerate(batches, 1):
        rows = [f"{depot},{kind},{usd},{parcels}" for depot, group in zip("AB", (a, b))
                for kind, (usd, parcels) in zip(("regular", "regular", "priority"), group)]
        random.Random(SEED + i).shuffle(rows)
        items[f"ratio-{i}"] = (
            "Which depot has the higher shipping cost per parcel (total eligible USD divided by "
            "total eligible parcels)? Each row is a batch. Regular batches count. The local rule "
            "either includes priority batches at both depots or excludes them at both. "
            "If the evidence does not determine the winner, choose INSUFFICIENT.\n"
            "depot,service,USD,parcels\n" + "\n".join(rows) + "\n" + rules[rule]
        )
    return items


def schedule() -> list[dict]:
    calls = []
    for case, body in cases().items():
        for arm, (position, cap, contract) in ARMS.items():
            directive = DIRECTIVES[contract]
            prompt = "\n".join((directive, body) if position == "first" else (body, directive))
            ident = sha(json_bytes([VERSION, case, arm, prompt]))[:32]
            calls.append(dict(call=ident, case=case, arm=arm, cap=cap,
                              prompt_sha256=sha(prompt.encode()), prompt=prompt))
    random.Random(SEED).shuffle(calls)
    calls.sort(key=lambda c: BLOCKS.index(c["cap"]))
    if (len(calls) != BUDGET or len({c["call"] for c in calls}) != BUDGET
            or sha(json_bytes(calls)) != SCHEDULE_SHA):
        raise ValueError("unexpected calibration schedule")
    return calls
