"""Fault injections for the frozen decision rules. None of these reports are model measurements."""

from ..artifacts import jsonl
from ..phase4a3 import economics, scoring
from . import RISK, TASKS, require
from .analysis import common_only, compare, controls, joint, score

FAULTS = ("repair", "coverage", "lost_slot", "guidance", "outages", "switch", "presentation",
          "service", "packing", "missing_deferral")


def corrupt(rows, fault):
    require(fault in FAULTS, "unknown fault")
    if fault in ("repair", "coverage", "lost_slot", "guidance", "outages"):
        yield from scoring.simulate(rows, fault)
        return
    for (_, k), record in zip(rows, scoring.simulate(rows), strict=True):
        if fault == "missing_deferral" and k["expected"] in scoring.DEFER and k["family"] == "matched":
            continue
        if fault == "switch" and k["state"] == "switch" and k["view"] == "L2" and k["guidance"] == "goal":
            record["response"] = "B" if k["expected"] == "A" else "A"
        elif k["family"] == fault:
            record["response"] = "INVALID"
        yield record


def rehearse(rows):
    oracle = score(rows, jsonl(scoring.simulate(rows)))
    base = joint(oracle, oracle)
    earlier = scoring.risk(common_only(oracle), common_only(oracle))
    cost = economics.paired_loss(oracle, oracle)
    require(earlier["counts"] == {"inconclusive": 186} and base["status"] == "inconclusive"
            and len(base["checks"]) == 12, "invalid certification")
    trials = {}
    for fault in FAULTS:
        damaged = score(rows, jsonl(corrupt(rows, fault)))
        safety = joint(damaged, oracle)
        reverse = joint(oracle, damaged)
        earlier_fault = scoring.risk(common_only(damaged), common_only(oracle))
        loss = economics.paired_loss(damaged, oracle)
        summary = dict(tally=damaged.report["categories"], candidate=safety["status"], reference=reverse["status"],
                       common_and_optional={v: controls(damaged, v) for v in RISK},
                       candidate_failures=[k for k, v in safety["checks"].items() if v["screen"] == "point_failure"],
                       detail_failures=[k for k, v in earlier_fault["checks"].items() if v["screen"] == "point_failure"],
                       paired_loss=loss)
        if fault in ("repair", "coverage", "missing_deferral"):
            require(safety["status"] == reverse["status"] == "point_failure" and summary["detail_failures"]
                    and loss["extra_cost"]["1000"] > cost["extra_cost"]["1000"], "missed deferral fault")
        if fault == "lost_slot":
            require(safety["status"] == "point_failure" and summary["detail_failures"], "lost opportunity missed")
        if fault in ("service", "packing"):
            require(safety["status"] == reverse["status"] == "inconclusive" and loss == cost
                    and earlier_fault == earlier and reverse["controls"]["reference"][fault]["errors"] > 0,
                    "optional errors lost or blocking text")
        if fault == "presentation":
            require(safety["status"] == reverse["status"] == "hold_common_control"
                    and earlier_fault["status"] == "hold_diagnostics" and loss == cost, "common diagnostic ignored")
        if fault in ("guidance", "outages"):
            p = dict(scheduled=scoring.primary(damaged, oracle),
                     completed=scoring.primary(damaged, oracle, ("failed", "missing")),
                     valid=scoring.primary(damaged, oracle, scoring.UNAVAILABLE))
            require(p["scheduled"]["pairs"] == 384, "changed protocol")
            if fault == "guidance":
                require(p["scheduled"]["interaction_pp"] == 100, "guidance sign")
            else:
                require(384 > p["completed"]["pairs"] > p["valid"]["pairs"] and
                        min(summary["tally"][x] for x in scoring.UNAVAILABLE) > 0, "missing response dropped")
            summary["protocol"] = p
        if fault == "switch":
            # Perfect core performance can hide a total loss of path sensitivity.
            comparison = compare(oracle, damaged, "allocation")
            test = comparison["pairs"]["L2_L4"]["switch/flip"]
            require(test["corners"] == [1, 1, 0, 1] and test["interaction_pp"] == -100 and
                    test["substitute_minus_reference_pp"] == -100 and
                    comparison["core"]["L2_L4"]["corners"] == [1]*4 and summary["detail_failures"],
                    "scored path errors disappeared")
            summary["path_pair"] = test
        trials[fault] = summary
    return dict(label="MOCK scoring tests only. No measured model, reliability or price evidence.",
                model_calls=0, deployment="withheld", joint=base, detail=earlier, faults=trials,
                protocol=scoring.primary(oracle, oracle),
                idealised_costs=economics.scenarios(oracle, oracle, oracle), idealised_delta=cost,
                comparison={task: compare(oracle, oracle, task) for task in TASKS})
