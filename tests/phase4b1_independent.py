"""Independent visible-text review. Requires only public prompts and portable replies."""

import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import product
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def parse(item):
    text = item["prompt"]
    require(hashlib.sha256(text.encode()).hexdigest() == item["prompt_sha256"], "prompt drift")
    rows = re.findall(r"^([AB]) (0\.\d{3})$", text, re.M)
    number = {name: Decimal(value) for name, value in rows}
    require(len(rows) == 2 and set(number) == {"A", "B"} and number["A"] != number["B"], "bad rates")
    header = text.splitlines()[3]
    mode = {"line kWh_per_kg": "plain", "item value_as_shown": "generic"}[header]
    direction, = re.findall(r"\b(?:higher|lower)\b", text)
    target = sorted(number, key=number.get)[int(direction == "higher")]
    return (mode, tuple(number[k] for k in "AB"), direction, rows[0][0]), target


def schedule(path):
    messages = [json.loads(line) for line in path.read_bytes().splitlines()]
    require(len(messages) == len({m["call"] for m in messages}) == 64, "bad size")
    groups, check = defaultdict(list), {}
    for p in messages:
        key, expected = parse(p)
        require(key not in check, "duplicate condition")
        check[key] = expected
        groups[re.sub(r"0\.\d{3}", "?", p["prompt"])].append(expected)
    tables = sorted({t for mode, t, d, first in check})
    require(len(tables) == 8 and
            set(check) == set(product(("plain", "generic"), tables, ("higher", "lower"), "AB")), "bad crossing")
    require(len(groups) == 32 and all(sorted(vals) == ["A", "B"] for vals in groups.values()), "unbalanced twins")
    return messages, tables


def recount(prompts, archive):
    messages, tables = schedule(prompts)
    result = {}
    for model in ("4b", "14b"):
        folder = archive / model
        receipts = json.loads((folder / "run.json").read_bytes())["inputs"]
        rows = map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines())
        hits, states, finishes = {}, Counter(), Counter()
        for p, r, encoded in zip(messages, rows, receipts, strict=True):
            for field in ("call", "cap", "prompt_sha256"):
                require(p[field] == r[field], "unpaired response")
            require(not r["retry_history"] and p["prompt_sha256"] == encoded["prompt_sha256"], "drift")
            key, answer = parse(p)
            states[r["state"]] += 1
            reply = None
            if r["state"] == "completed":
                output = r["raw"]["response"]
                require(encoded == output["input"], "preflight mismatch")
                finishes[output["finish"]] += 1
                reply = output["text"].strip(" \r\t\n")
            hits[key] = reply == answer
        modes = {}
        for mode in ("plain", "generic"):
            totals = {str(a) + "/" + str(b): sum(hits[mode, (a, b), d, f]
                      for d, f in product(("higher", "lower"), "AB")) for a, b in tables}
            directions = {d: sum(hits[mode, t, d, f] for t, f in product(tables, "AB"))
                          for d in ("higher", "lower")}
            modes[mode] = dict(correct=sum(totals.values()), complete=sum(v == 4 for v in totals.values()),
                               table_scores=totals, directions=directions)
        result[model] = dict(states=dict(states), finishes=dict(finishes), modes=modes,
                             plain_at_least_seven=modes["plain"]["complete"] >= 7)
    return result


if __name__ == "__main__":
    print(json.dumps(recount(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
