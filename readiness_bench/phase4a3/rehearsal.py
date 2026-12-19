"""Exercise the actual denominator and costing code with explicitly labelled simulated faults."""

from ..artifacts import jsonl
from . import PLAN, require
from .audit import TASKS
from .economics import paired_loss, scenarios
from .scoring import UNAVAILABLE, interactions, primary, risk, score, simulate


def rehearse(rows):
    oracle = score(rows,jsonl(simulate(rows)))
    result = risk(oracle,oracle)
    base = paired_loss(oracle,oracle)
    require(result["status"]=="inconclusive", "small oracle sample certified")
    checks = {}
    for fault in ("repair","coverage","diagnostic","outages","guidance","lost_slot"):
        damaged = score(rows,jsonl(simulate(rows,fault)))
        screen = risk(damaged,oracle)
        loss = paired_loss(damaged,oracle)
        if fault in ("repair","coverage","lost_slot"):
            require(screen["status"]=="point_failure" and loss["extra_cost"]["1000"]>base["extra_cost"]["1000"],
                    "unpriced or undetected safety fault")
        if fault=="diagnostic":
            require(screen["status"]=="hold_diagnostics" and loss==base, "control leakage")
        contrasts = dict(scheduled=primary(damaged,oracle),
                         completed=primary(damaged,oracle,("failed","missing")),
                         valid=primary(damaged,oracle,UNAVAILABLE))
        if fault=="guidance":
            require(contrasts["scheduled"]["interaction_pp"]==100, "interaction sign or weighting")
        if fault=="outages":
            require(contrasts["scheduled"]["pairs"]==384 and
                    contrasts["completed"]["pairs"]>contrasts["valid"]["pairs"] and
                    all(damaged.report["categories"][c]>0 for c in UNAVAILABLE), "lost failure")
        checks[fault] = dict(outcomes=damaged.report,status=screen["status"],cost=loss,primary=contrasts,
            failed_checks=[k for k,v in screen["checks"].items() if v["screen"]=="point_failure"],
            readiness={task:{g:interactions(oracle,damaged,task,g) for g in PLAN["guidance"]} for task in TASKS})
    return dict(label="MOCK only. No human, model or measured cost evidence.", flawless=result,
                idealised_costs=scenarios(oracle,oracle,oracle),idealised_delta=base, faults=checks,
                inference_authorized=False, recommendation="withheld")
