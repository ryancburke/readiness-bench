"""Recheck the earlier cue findings using only other seeds for each training table."""

from collections import Counter, defaultdict
from itertools import product

from ..prompts import LAYOUTS, render
from ..validity.cues import _held_out, features
from .analysis import canonical
from .sampling import DESIGN, FLIP, stream
from .schedule import Observation


def audit(rows: list[Observation]) -> tuple[list[dict], list[dict]]:
    # All layouts and guidance levels in the original orientation, as in Phase 2A.
    # Also check the flagged raw row-order cues under each controlled transformation.
    tables = defaultdict(lambda: defaultdict(Counter))
    for t in canonical(rows):
        k, site = t.key, t.case.site
        visible = site.policy if k.supplied else None
        tasks = {"all": k.expected, "supplied" if k.supplied else "withheld": k.expected}
        if not k.supplied:
            tasks["hidden_ambiguity"] = "solvable" if t.case.group == "stable" else "ambiguous"
            if t.case.group == "stable":
                tasks["stable_withheld"] = k.expected
        for layout, guided in product(LAYOUTS, (False, True)):
            cues = features(render(site.runs, layout, visible, guided))
            for task, label in tasks.items():
                for name, value in cues.items():
                    tables[k.arm, task, "baseline", name][k.seed][k.supplied, value, label] += 1
                tables[k.arm, task, "baseline", "unconditional"][k.seed][False, "", label] += 1

    for t in rows:
        k, site = t.key, t.case.site
        if k.population == "ambiguous":
            continue
        rows_in_order = t.case.orders()[k.order]
        lines = "".join(r.line for r in rows_in_order)
        types = "".join(r.kind for r in rows_in_order)
        if k.swapped:
            lines = lines.translate(str.maketrans("AB", "BA"))
        variant = f"{k.order}-{'swapped' if k.swapped else 'original'}"
        for name, value in (("last", lines[-1]), ("line_order", lines),
                            ("type_order", types), ("policy_presence", "")):
            tables[k.arm, k.population, variant, name][k.seed][k.supplied, value, k.expected] += 1

    scores = {}
    seeds = DESIGN["seeds"]
    for key, folds in tables.items():
        if set(folds) != set(seeds):
            raise ValueError("missing cue audit fold")
        rates = {str(s): _held_out(folds, s) for s in seeds}
        rates["pooled"] = tuple(map(sum, zip(*rates.values())))
        scores[key] = rates

    report, flags = [], []
    for (arm, task, variant, name), rates in sorted(scores.items()):
        baseline = scores[arm, task, variant, "policy_presence"]
        positive = sum(rates[str(s)][0] > baseline[str(s)][0] for s in seeds)
        for seed, (hits, n, unseen) in rates.items():
            lift = 100 * (hits - baseline[seed][0]) / n
            flagged = (seed == "pooled" and lift > DESIGN["minimum_difference_pp"]
                       and positive >= DESIGN["minimum_positive_seeds"])
            row = {
                "arm": arm, "task": task, "presentation": variant, "feature": name, "seed": seed,
                "scheduled": n, "correct": hits, "unseen": unseen, "success_pct": round(100 * hits / n, 6),
                "lift_pp": round(lift, 6), "positive_seeds": positive, "flag": flagged,
            }
            report.append(row)
            if flagged:
                flags.append(row)
    return report, flags


def type_order_check(rows: list[Observation]) -> list[dict]:
    """Post-hoc check of N/C order, including ties in the trained majority table."""
    groups = defaultdict(list)
    for t in canonical(rows):
        if t.key.supplied:
            groups[t.key.arm].append((t.key.seed, t.key.expected, t.case.group,
                                      "".join(r.kind for r in t.case.site.runs)))
    output = []
    for arm, sites in groups.items():
        for repeat in range(51):
            rng = stream(arm, "type-order-followup", repeat)
            tables = defaultdict(lambda: defaultdict(Counter))
            for seed, label, group, order in sites:
                sequence = "".join(rng.sample(order, len(order))) if repeat else order
                for swapped, winner in ((False, label), (True, FLIP[label])):
                    tables["supplied", swapped][seed][True, sequence, winner] += 1
                    if group == "stable":
                        tables["stable_hidden", swapped][seed][False, sequence, winner] += 1
            for (population, swapped), folds in sorted(tables.items()):
                hits, n, unseen = map(sum, zip(*(_held_out(folds, s) for s in folds)))
                output.append({"arm": arm, "population": population, "swapped": swapped,
                               "repeat": repeat, "correct": hits, "sites": n,
                               "unseen": unseen, "accuracy_pct": round(100 * hits / n, 6)})
    return output
