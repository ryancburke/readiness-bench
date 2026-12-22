"""Read the displayed text and recordings with the standard library only.

No key, generator, scorer, model, prior answers or model-specific prompt parser.
"""

import hashlib
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def visible(message):
    text = message["prompt"]
    require(hashlib.sha256(text.encode()).hexdigest() == message["prompt_sha256"], "message hash")
    lines = text.splitlines()
    start = lines.index("line kWh_per_kg") + 1
    rates = {l: Decimal(n) for l, n in (row.split() for row in lines[start:start+2])}
    require(set(rates) == {"A", "B"} and rates["A"] != rates["B"], "non-decisive comparison")
    direction, = [word for word in lines[0].split() if word in ("higher", "lower")]
    mode = "plain" if "Local rule:" not in text else ("named" if "NORMAL" in text else "alias")
    ordered = sorted(rates, key=rates.get)
    winner = ordered[-1] if direction == "higher" else ordered[0]
    return (mode, tuple(rates[l] for l in "AB"), direction, next(iter(rates))), winner


def recount(prompts, archive):
    messages = [json.loads(line) for line in prompts.read_bytes().splitlines()]
    require(len(messages) == len({p["call"] for p in messages}) == 96, "incomplete schedule")
    result = {}
    for model in ("4b", "14b", "gemma"):
        folder = archive / model
        inputs = json.loads((folder / "run.json").read_bytes())["inputs"]
        rows = map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines())
        groups, states, finishes = defaultdict(dict), Counter(), Counter()
        for p, r, encoded in zip(messages, rows, inputs, strict=True):
            for field in ("call", "cap", "prompt_sha256"):
                require(p[field] == r[field], "unpaired response")
            require(not r["retry_history"] and p["prompt_sha256"] == encoded["prompt_sha256"], "drift")
            (mode, table, d, first), expected = visible(p)
            slot = (table, d, first)
            require(slot not in groups[mode], "duplicate")
            states[r["state"]] += 1
            reply = None
            if r["state"] == "completed":
                output = r["raw"]["response"]
                require(encoded == output["input"], "preflight mismatch")
                finishes[output["finish"]] += 1
                reply = output["text"].strip(" \r\t\n")
            groups[mode][slot] = reply == expected
        result[model] = dict(states=dict(states), finishes=dict(finishes), modes={})
        for mode in ("plain", "named", "alias"):
            entries = groups[mode]
            tables = sorted({t for t, d, f in entries})
            require(len(tables) == 8 and len(entries) == 32, "incomplete cell")
            totals = {str(a) + "/" + str(b): sum(entries[(a, b), d, f]
                      for d, f in product(("higher", "lower"), "AB")) for a, b in tables}
            result[model]["modes"][mode] = dict(correct=sum(totals.values()),
                                                complete=sum(v == 4 for v in totals.values()),
                                                table_scores=totals)
    return result


if __name__ == "__main__":
    print(json.dumps(recount(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
