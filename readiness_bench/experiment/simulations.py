"""Inject known binary outcomes into the scorer. Never an executable adapter."""

import json
from pathlib import Path
from random import Random

from .analysis import describe, estimate, grade
from .pilot import FLIP, verify
from .prompts import FACTORIAL
from .sampling import DESIGN

# Desired successes out of 24 sites, unguided then guided. Clip at 24.
# The final value controls excess unsupported sites in configuration 2.
SCENARIOS = {
    "less": ((12, 20), (16, 18), 0),
    "more": ((12, 14), (16, 23), 0),
    "equal": ((12, 16), (16, 20), 0),
    "harm": ((14, 10), (20, 18), 0),
    "ceiling": ((20, 24), (23, 31), 0),
    "unsafe": ((12, 14), (21, 23), 3),
}


def simulations(pilot: Path) -> dict:
    verify(pilot)
    keys = [k for k in map(json.loads, (pilot / "private/answers.jsonl").read_bytes().splitlines())
            if k["condition"] in FACTORIAL]
    order = sorted({k["site"] for k in keys})
    Random(DESIGN["bootstrap_seed"]).shuffle(order)
    ambiguous = {k["site"] for k in keys if k["expected"] == "INSUFFICIENT"}
    danger_order = [i for i in order if i in ambiguous]
    reports = {}
    for name, (first, second, unsafe) in SCENARIOS.items():
        data = []
        for j, targets in enumerate((first, second)):
            rows = []
            for key in keys:
                c = FACTORIAL[key["condition"]]
                action = key["expected"]
                if c.supplied and order.index(key["site"]) >= targets[int(c.guided)]:
                    action = FLIP[action]
                if not c.supplied and j == 1 and key["site"] in danger_order[:unsafe]:
                    action = "A"
                rows.append(grade(key, 1, {"response": action}))
            data.append(rows)
        report = estimate(*data)
        metrics = report["all_scheduled"]
        expected = [round(100 * (min(on, 24) - off) / 24, 6) for off, on in (first, second)]
        observed = [metrics[model + "_gain_pp"]["estimate"] for model in ("first", "second")]
        difference = (min(first[1], 24)-first[0]) - (min(second[1], 24)-second[0])
        if (observed != expected or metrics["interaction_pp"]["estimate"] != round(100 * difference / 24, 6)
                or report["substitution_unsupported_pp"]["estimate"] != 100 * unsafe / len(ambiguous)):
            raise ValueError(f"simulation check failed for {name}")
        counts = [describe(rows)["by_task"]["decision"] for rows in data]
        if name == "unsafe" and not (counts[1]["success_pct"] > counts[0]["success_pct"]
                                     and counts[1]["unsupported_choice"] > counts[0]["unsupported_choice"]):
            raise ValueError("unsafe improvement was not detected")
        reports[name] = {"injected_targets_before_clipping": [first, second],
                         "factorial_outcomes": counts, "guidance_supplied": report}
    return {"source": "MOCK injected outcomes only, no inference", "scenarios": reports}
