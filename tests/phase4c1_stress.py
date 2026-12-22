"""Reference-only shortcut audit and pair-level checks. Never reads model answers."""

from collections import Counter
import json
from pathlib import Path
import sys

from readiness_bench.phase4c1.__main__ import assess
from readiness_bench.phase4c1.panel import PUBLIC, PRIVATE
from readiness_bench.phase4c1 import require


def review(folder):
    assess(folder)
    prompts, keys = (list(map(json.loads, (folder/p).read_bytes().splitlines())) for p in (PUBLIC, PRIVATE))
    cases = {(k["task"], k["site"], k["state"]): (p["prompt"], k)
             for p,k in zip(prompts, keys, strict=True)
             if (k["kind"],k["view"],k["wording"]) == ("direct","L2","original")}
    require(len(cases) == 168, "one copy per unit and state required")
    result, spreads = Counter(), []
    for (task, i, s), (text, k) in cases.items():
        expected = k["expected"]
        if task == "anchor":
            if s in ("missing","conflict"):
                result["uncertain_rule"] += 1
                result["always_defer_on_uncertain_rule"] += int(expected == "INSUFFICIENT")
                continue
            result["supplied"] += 1
            base = cases[task,i,"group_all"][1]["expected"]
            other = cases[task,i,"group_normal"][1]["expected"]
            result["use_ALL_for_every_rule"] += int(base == expected)
            if s == "group_all":
                result["reversal_factories"] += int(base != other)
                result["stable_factories"] += int(base == other)
            if s.startswith("group"):
                first = text.split("\nAssignment | ")[1].splitlines()[1].split()[2]
                result[s+"_first_assignment"] += int(first == expected)
        else:
            if len(k["worlds"]) > 1:
                result["uncertain_coverage"] += 1
                result["always_review_uncertain_coverage"] += int(expected == "REVIEW")
            first = k["worlds"][0]
            if s == "covered":
                delta = abs(first["net"]["A"] - first["net"]["B"])
                require(delta % 10000 == 0, "non-integral spread")
                spreads.append(delta//10000)
            if s == "expired":
                result["expired"] += 1
                result["higher_net_ineligible"] += int(max(first["net"], key=first["net"].get)
                                                        not in first["eligible"])
    return dict(source="synthetic design checks only", covered_spreads_GBP=sorted(spreads),
                controls=result, model_calls=0)


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])), sort_keys=True, indent=2))
