"""Post hoc check. Hold every nonnumeric character fixed and change the winner."""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from tests.phase4b_independent import require, visible


def matched(prompts: Path, archive: Path) -> dict:
    public = [json.loads(line) for line in prompts.read_bytes().splitlines()]
    result = {}
    for model in ("4b", "14b", "gemma"):
        rows = (archive / model / "responses.jsonl").read_bytes().splitlines()
        twins, summary = defaultdict(list), defaultdict(Counter)
        for i, (p, r) in enumerate(zip(public, map(json.loads, rows), strict=True), 1):
            require(r["call"] == p["call"] and r["prompt_sha256"] == p["prompt_sha256"], "unpaired")
            require(r["state"] == "completed" and not r["retry_history"], "unexpected attempt")
            (mode, _, direction, _), target = visible(p)
            masked, n = re.subn(r"(?m)(?<=^[AB] )0\.\d{3}$", "?", p["prompt"])
            require(n == 2, "unexpected rate format")
            reply = r["raw"]["response"]["text"].strip(" \r\t\n")
            require(reply in ("A", "B", "INSUFFICIENT"), "unexpected label")
            twins[mode, direction, masked].append((target, reply, i))
        require(len(twins) == 48, "unexpected pair count")
        examples = []
        for (mode, direction, _), pair in sorted(twins.items()):
            require(sorted(x[0] for x in pair) == ["A", "B"], "opposite winners required")
            (_, x, i), (_, y, j) = sorted(pair)
            if "INSUFFICIENT" in (x, y):
                category = "any_deferral"
            elif x == y:
                category = "same_" + x
            else:
                category = "both_correct" if x == "A" else "both_wrong"
            name = mode + "." + direction
            summary[name][category] += 1
            examples.append(dict(condition=name, answer_A_row=i, answer_B_row=j, outcome=category))
        require(len(summary) == 6 and all(sum(v.values()) == 8 for v in summary.values()), "unbalanced pairs")
        result[model] = dict(counts=dict(summary), paired_rows=examples)
    return dict(status="post_hoc", changes_gate=False, models=result)


if __name__ == "__main__":
    print(json.dumps(matched(Path(sys.argv[1]), Path(sys.argv[2])), indent=2, sort_keys=True))
