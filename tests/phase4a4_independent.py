"""Recompute the complete public schedule before reading any private answer. Standard library only."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

if __package__:
    from .phase4a3_independent import energy, portfolio, read
else:
    from phase4a3_independent import energy, portfolio, read


def check(folder: Path) -> dict:
    if not __debug__:
        raise ValueError("assertions required")
    predicted = {}
    public = (folder/"prompts.jsonl").read_bytes()
    for message in map(json.loads, public.splitlines()):
        ident, text = message["id"], message["prompt"]
        assert set(message) == {"id", "prompt"} and ident not in predicted
        assert ident == hashlib.sha256(("phase4a4-development-v1\n"+text).encode()).hexdigest()[:32]
        records, question = read(text)
        task = "anchor" if "Run" in records else "allocation"
        solver = energy if task == "anchor" else portfolio
        predicted[ident] = (task, *solver(records, question))
    counts = Counter()
    keys = (folder/"private/key.jsonl").read_bytes()
    for k in map(json.loads, keys.splitlines()):
        result = predicted.pop(k["id"])
        assert result == (k["task"], k["expected"], k["worlds"], k.get("authority")), k["id"]
        counts[result[0]] += 1
    assert not predicted and sum(counts.values()) == 28_872
    return dict(checked=sum(counts.values()), tasks=counts, model_calls=0, keys_sha256=hashlib.sha256(keys).hexdigest(),
                public_sha256=hashlib.sha256(public).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(check(parser.parse_args().folder), sort_keys=True, indent=2))
