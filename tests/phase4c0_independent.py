"""Recount Phase 4C.0 with the independent decimal reader, without the private key."""

import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

from tests.phase4b1_independent import parse, require, schedule


def recount(prompts, archive):
    messages, tables = schedule(prompts)
    result = {}
    for model in ("4b", "9b"):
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
