"""Six new shipping tables and their exact entity-label permutations."""

from random import Random

from ..artifacts import json_bytes
from ..calibration.panel import DIRECTIVES
from ..experiment.pilot import sha

VERSION = "phase3b-swap-v1"
BUDGET = 12
SEED = 32001
CAP = 32
SCHEDULE_SHA = "9d3697c5b1a98dce9e1bd5ff0a260c2f71c523a3e6002511672a0eb43a526cc5"
INPUT_SHA = "1a3889810525e4908cd181b15068a8cf0d04e861d13d4e7eb6153ad7a74b6bfc"
QUESTION = (
    "Which depot has the higher shipping cost per parcel (total eligible USD divided by "
    "total eligible parcels)? Each row is a batch. Regular batches count. The local rule "
    "either includes priority batches at both depots or excludes them at both. "
    "If the evidence does not determine the winner, choose INSUFFICIENT.\n"
    "depot,service,USD,parcels"
)
POLICIES = {
    "exclude": "Exclude priority batches.",
    "include": "Include priority batches.",
    "unknown": "The local rule was not recorded.",
}
FLIP = {"A": "B", "B": "A"}

# Each tuple gives the depot, service (regular or priority), USD and parcels in display order.
BATCHES = {
    "S1": ("exclude", (("A", "regular", 68, 8), ("B", "regular", 30, 6),
                       ("B", "priority", 108, 9), ("A", "priority", 12, 9),
                       ("A", "regular", 52, 7), ("B", "regular", 42, 6))),
    "S2": ("include", (("A", "priority", 10, 10), ("B", "regular", 42, 7),
                       ("A", "regular", 72, 9), ("B", "priority", 130, 8),
                       ("B", "regular", 24, 5), ("A", "regular", 63, 6))),
    "S3": ("unknown", (("B", "priority", 84, 10), ("A", "regular", 54, 6),
                       ("B", "regular", 60, 12), ("A", "priority", 20, 6),
                       ("B", "regular", 48, 9), ("A", "regular", 72, 8))),
    "S4": ("unknown", (("B", "regular", 48, 6), ("A", "regular", 56, 14),
                       ("A", "regular", 48, 12), ("B", "priority", 24, 6),
                       ("A", "priority", 80, 8), ("B", "regular", 44, 5))),
    "S5": ("unknown", (("A", "regular", 56, 7), ("B", "priority", 132, 9),
                       ("B", "regular", 40, 8), ("A", "regular", 63, 9),
                       ("A", "priority", 12, 8), ("B", "regular", 25, 5))),
    "S6": ("unknown", (("B", "regular", 80, 10), ("A", "regular", 42, 7),
                       ("B", "priority", 10, 8), ("A", "regular", 36, 9),
                       ("B", "regular", 42, 6), ("A", "priority", 132, 6))),
}


def render(case: str, swapped: bool) -> str:
    rule, rows = BATCHES[case]
    lines = [f"{FLIP[d] if swapped else d},{kind},{usd},{parcels}" for d, kind, usd, parcels in rows]
    return "\n".join([QUESTION, *lines, POLICIES[rule], DIRECTIVES["label"]])


def schedule() -> list[dict]:
    # Separate partners and counterbalance which presentation appears first.
    rng = Random(SEED)
    # Each half has two of each target and balanced first rows on decisive cases.
    swapped_first = {"S1", "S4", "S6"}
    calls = []
    for second in (False, True):
        order = list(BATCHES)
        rng.shuffle(order)
        for case in order:
            swapped = (case in swapped_first) != second
            text = render(case, swapped)
            digest = sha(text.encode())
            calls.append(dict(case=case, swapped=swapped, prompt=text, prompt_sha256=digest,
                              call=sha(json_bytes([VERSION, digest]))[:32]))
    if (len(calls) != BUDGET or len({c["call"] for c in calls}) != BUDGET
            or sha(json_bytes(calls)) != SCHEDULE_SHA):
        raise ValueError("unexpected label-swap schedule")
    return calls
