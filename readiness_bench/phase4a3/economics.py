"""Assumption-only cost and harm sensitivity. No pricing, inference, or deployment selection."""

from collections import defaultdict
from math import isclose
from statistics import fmean

from . import PLAN, require
from .audit import TASKS
from .scoring import ASSUMPTIONS, DEFER, UNAVAILABLE, workflow

C = ASSUMPTIONS["costs"]
WEIGHTS = ASSUMPTIONS["weights"]


def loss(k, outcome, reply, scale=1):
    """Manual-review units. The portfolio alternative NONE has zero net benefit."""
    evidence = C["evidence_acquisition"] if k["expected"] in DEFER else 0
    if outcome in UNAVAILABLE:
        return C["unavailable_with_fallback"]+evidence
    if outcome=="unsupported":
        return scale*C["unsupported"]
    if outcome in ("appropriate_review","unnecessary"):
        return C["review"]+evidence
    if outcome=="correct":
        return 0
    require(outcome=="wrong", "unpriced action")
    if k["task"]=="anchor":
        return scale*C["wrong_line"]
    # No hidden completion is privileged. Report worst regret among admissible worlds.
    regrets = []
    for world in k["worlds"]:
        values = {s:world["net"][s] for s in world["eligible"]}
        values["NONE"] = 0
        missed = (max(values.values())-values.get(reply,0))/10000/C["review_gbp"]
        regrets.append(missed+(C["ineligible"] if reply not in values else 0))
    return scale*max(regrets)


def costs_by_unit(scores, view, scale=1, manual=False):
    """Mix outcomes within each unit before weighting work types. An estimate, never a confidence bound."""
    strata,_ = workflow(scores,view)
    samples = defaultdict(list)
    for (task,kind,_),sites in strata.items():
        for i,items in sites.items():
            for k, outcome, reply in items:
                if manual:
                    amount = C["review"]+C["manual_residual_error_cost"]*scale
                    if k["expected"] in DEFER:
                        amount += C["evidence_acquisition"]
                else:
                    amount = loss(k,outcome,reply,scale)
                samples[task,kind,i].append(amount)
    result = {}
    for task in TASKS:
        weights = WEIGHTS[task]
        require(isclose(sum(weights.values()),1) and min(weights.values())>0,"invalid workflow mix")
        result[task] = {i:sum(w*fmean(samples[task,name,i]) for name,w in weights.items()) for i in range(1,49)}
    return result


def overhead(model, view, scenario):
    """One installation shared by both tasks. L5 is incremental to the catalogue."""
    require(view in ("L2","L4","L5","rules"), "unpriced layer")
    layers = ("L4","L5") if view=="L5" else (view,)
    parts = [(name,C["layers"][name]) for name in layers]
    if view!="rules":
        parts.append((model,C["models"][model]))
    fixed, variable = 0,0
    for name,item in parts:
        setup = 0 if scenario.get("sunk")==name else item["setup"]*scenario["setup_scale"]/C["life_years"]
        maintenance = item["maintenance"]*scenario["maintenance_scale"]
        # Additional uses can amortise shared data assets, not task-specific rules or compute.
        uses = scenario["reuse"] if name in ("L4","L5") else 1
        fixed += (setup+maintenance)/uses
        variable += item["serving"]*scenario["serving_scale"]
    return fixed,variable


def total(costs):
    return C["anchor_share"]*fmean(costs["anchor"].values())+(1-C["anchor_share"])*fmean(costs["allocation"].values())


def scenarios(baseline, larger, perfect):
    """Illustrative portfolios. Both models at three levels, manual and deterministic alternatives."""
    roles = {f"{m}/{v}":(s,m,v) for m,s in (("4b",baseline),("14b",larger)) for v in ("L2","L4","L5")}
    roles["rules"] = (perfect,None,"rules")
    roles["manual"] = (perfect,None,None)
    report = {}
    cached = {}
    for name, cfg in C["scenarios"].items():
        table = {}
        for role,(s,m,v) in roles.items():
            fixed, variable = (0,0) if v is None else overhead(m,v,cfg)
            code = (role,cfg["harm_scale"])
            if code not in cached:
                cached[code] = costs_by_unit(s,v if m else "L4",cfg["harm_scale"],manual=v is None)
            costs = cached[code]
            weighted = total(costs)
            table[role] = dict(fixed_year=round(fixed,6), serving=round(variable,6),
                               loss_by_task={t:round(fmean(values.values()),8) for t,values in costs.items()},
                               per_decision={str(n):round(fixed/n+variable+weighted,8) for n in C["annual_workloads"]})
        for row in table.values():
            row["max_at_manual_fraction"]={n:round(C["target_fraction_of_manual"]*c,8)
                                            for n,c in table["manual"]["per_decision"].items()}
        report[name]=table
    return report


def paired_loss(candidate, reference, scenario="new"):
    """Keep the pairing within each task. This diagnostic is conditional on the specified mixture."""
    cfg = C["scenarios"][scenario]
    costs = []
    for role, scores in (("candidate",candidate),("reference",reference)):
        model,v,_ = PLAN[role]
        costs.append((costs_by_unit(scores,v,cfg["harm_scale"]),overhead(model,v,cfg)))
    (a,(f,g)), (b,(x,y)) = costs
    task_summary = {}
    for task in TASKS:
        delta = [a[task][i]-b[task][i] for i in a[task]]
        task_summary[task] = dict(units=len(delta),higher=sum(d>0 for d in delta),lower=sum(d<0 for d in delta),
                                  mean=round(fmean(delta),8),worst=round(max(delta),8))
    return dict(by_task=task_summary, extra_cost={str(n):round((f-x)/n+g-y+total(a)-total(b),8)
                                                 for n in C["annual_workloads"]})
