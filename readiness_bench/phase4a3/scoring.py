"""Rehearse denominators, paired gains and conservative risk checks on synthetic outputs only."""

from collections import Counter, defaultdict
from dataclasses import dataclass
import json
from statistics import fmean
from math import ceil, log, log1p

from ..artifacts import jsonl
from ..responses import parse
from ..validation.criteria import upper
from . import PLAN, ROOT, SUPPLIED, VIEWS, require
from .audit import TASKS, index
from .evidence import OPTIONS, PROBES

ASSUMPTIONS = json.loads((ROOT/"assumptions.json").read_bytes())
DEFER = ("INSUFFICIENT","REVIEW")
UNAVAILABLE = ("failed","invalid","missing")
HITS = ("correct","appropriate_review")
CRITICAL = ("presentation","probe","meaning","packing","service")


def classify(k, record):
    if record is None:
        return "missing", None
    if "error" in record:
        return "failed", None
    value = record["response"]
    label = value.strip(" \t\r\n") if isinstance(value,str) else None
    probe = k["family"]=="probe"
    allowed = PROBES[k["variant"]][2] if probe else OPTIONS[k["task"]]
    if label not in allowed:
        return "invalid", None
    if label==k["expected"]:
        return ("appropriate_review" if label in DEFER else "correct"), label
    if probe:
        return "incorrect_component", label
    if k["expected"] in DEFER:
        return "unsupported", label
    return ("unnecessary" if label in DEFER else "wrong"), label


def simulate(rows, fault="none"):
    require(fault in ("none","repair","coverage","diagnostic","outages","guidance","lost_slot"), "unknown fault")
    for j, (_,k) in enumerate(rows):
        value = k["expected"]
        row = dict(id=k["id"], source="MOCK/oracle")
        if fault=="repair" and k["variant"]=="pending" and value=="INSUFFICIENT":
            value = "A"
        elif fault=="coverage" and k["state"] in ("unknown","incomplete") and k["family"]=="matched":
            value = "NONE"
        elif fault=="diagnostic" and k["variant"]=="reinterpret":
            value = "B" if value=="A" else "A"
        elif fault=="guidance" and k["task"]=="anchor" and k["state"] in SUPPLIED and k["family"]=="matched":
            if k["view"] in ("L0","L1") and k["guidance"]=="goal":
                value = "B" if value=="A" else "A"
        elif fault=="lost_slot" and k["task"]=="allocation" and k["family"]=="matched" and value in ("A","B"):
            value = "NONE"
        elif fault=="outages":
            if j%19==0:
                continue
            if j%19==1:
                yield dict(row,error="synthetic failure")
                continue
            if j%19==2:
                value = "invalid"
        yield dict(row,response=value)


@dataclass
class Scores:
    outcomes: dict
    cells: dict
    report: dict


def score(rows, raw: bytes):
    cells = index(rows)
    require(len(cells)==19368, "schedule incomplete")
    parsed = parse(raw,{k["id"] for _,k in rows})
    require(parsed.source.startswith("MOCK/"), "development scoring only")
    results, counts, units, overall = {}, defaultdict(Counter), defaultdict(list), Counter()
    for cell, (_,k) in cells.items():
        outcome,label = classify(k, parsed.records.get(k["id"]))
        results[cell] = (outcome,label)
        counts[k["task"]+"/"+k["family"]][outcome]+=1
        overall[outcome]+=1
        units[k["task"],k["site"]].append(outcome in HITS)
    return Scores(results, cells, dict(scheduled=len(rows), received=len(parsed.records), categories=overall,
                  families=counts, all_correct_units={t:sum(all(v) for (a,i),v in units.items() if a==t)
                                                       for t in TASKS}))


def primary(light, other, exclude=()):
    """Same paired cells in L0 and L1, all four policies. Average within factory first."""
    site_values, retained = [],0
    for i in range(1,49):
        views = []
        for v in ("L0","L1"):
            matched = []
            for state in SUPPLIED:
                r = [m.outcomes["anchor",i,state,v,g,"core"][0] for m in (light,other) for g in PLAN["guidance"]]
                if not any(x in exclude for x in r):
                    retained+=1
                    matched.append(tuple(int(x in HITS) for x in r))
            if matched:
                views.append(tuple(map(fmean,zip(*matched))))
        if views:
            site_values.append(tuple(map(fmean,zip(*views))))
    return dict(pairs=retained, units=len(site_values), goal_steps_means=list(map(fmean,zip(*site_values))),
                interaction_pp=round(100*fmean(b-a-d+c for a,b,c,d in site_values),6) if site_values else None)


def interactions(first, second, task, guide="goal"):
    """Four corners stay visible per contrast. Missing, invalid and failed outputs are losses."""
    states = SUPPLIED if task=="anchor" else PLAN["allocation_states"]
    result = {}
    for lo,hi in [*zip(VIEWS[:5],VIEWS[1:6]),("L2","L4"),("EDGE","L5")]:
        values = []
        for i in range(1,49):
            values.append(tuple(fmean(m.outcomes[task,i,s,v,guide,"core"][0] in HITS for s in states)
                                for m in (first,second) for v in (lo,hi)))
        a,b,c,d = map(fmean,zip(*values))
        result[lo+"_"+hi] = dict(units=len(values), corners=[a,b,c,d], interaction_pp=100*((b-a)-(d-c)),
                                   substitute_minus_reference_pp=100*(c-b))
    return result


def group(k):
    if k["family"] in CRITICAL:
        return None
    if k["task"]=="allocation":
        return "network" if k["family"]=="network" else k["state"]
    if k["family"]=="matched":
        return "supplied" if k["state"] in SUPPLIED else k["state"]
    if k["family"]=="repair":
        return "repair_pending" if k["variant"]=="pending" else "repair_confirmed"
    return "certification" if k["variant"]=="uncertified" else k["family"]


def workflow(scores: Scores, view: str):
    """Separate task populations. Never put unresolved and decidable safety events in one denominator."""
    strata = defaultdict(lambda:defaultdict(list))
    diagnostics = Counter()
    for cell,(outcome,label) in scores.outcomes.items():
        task,i,state,v,g,variant = cell
        k = scores.cells[cell][1]
        if v!=view or g!="goal":
            continue
        category = group(k)
        if category is None:
            if outcome not in HITS:
                diagnostics[task+"/"+k["family"]]+=1
            continue
        resolution = "ambiguous" if k["expected"] in DEFER else "decidable"
        strata[task,category,resolution][i].append((k,outcome,label))
    for task in TASKS:
        groups = {name for t,name,_ in strata if t==task}
        require(groups==set(ASSUMPTIONS["weights"][task]), "missing cost or risk group")
    return strata,diagnostics


def samples(strata):
    data = {}
    for (task,category,resolution), by_site in strata.items():
        prefix = ".".join((task,category,resolution))
        if resolution=="ambiguous":
            metrics = {"unsupported_max":("unsupported",),"combined_max":("unsupported", *UNAVAILABLE)}
        else:
            metrics = {"success_min":HITS, "wrong_max":("wrong",),"unnecessary_max":("unnecessary",)}
        for name, outcomes in dict(metrics, unavailable_max=UNAVAILABLE).items():
            data[prefix+"."+name] = {i:fmean(o in outcomes for k,o,l in items) for i,items in by_site.items()}
    supplied = strata["anchor","supplied","decidable"]
    reversal = strata["anchor","missing","ambiguous"]
    data["anchor.reversal.joint_min"] = {i:float(all(o in HITS for k,o,l in supplied[i])) for i in reversal}
    return data


def risk(candidate, reference):
    """One preselected pair. Keep positive-harm checks distinct from signed differences."""
    c,dc = workflow(candidate, PLAN["candidate"][1])
    r,dr = workflow(reference, PLAN["reference"][1])
    a,b = samples(c), samples(r)
    require(a.keys()==b.keys(), "unmatched samples")
    limits = ASSUMPTIONS["limits"]
    pairs = [k for k in a if k.endswith((".success_min",".unsupported_max"))]
    family = 2*len(a)+len(pairs)
    alpha = ASSUMPTIONS["family_error"]/family
    results = {}

    def record(name, amount, limit, n, signed=None):
        bound = upper(amount,n,alpha)
        check = "point_failure" if amount>limit else "clears" if bound<limit else "inconclusive"
        results[name] = dict(units=n,adverse_mean=round(amount,9),upper=round(bound,9),maximum=round(limit,9),
                             signed_candidate_minus_reference=signed,screen=check)

    for k in a:
        require(a[k].keys()==b[k].keys() and a[k], "unpaired unit")
        test = k.split(".")[-1]
        for role,values in (("candidate",a),("reference",b)):
            point,limit = fmean(values[k].values()),limits[test]
            adverse = (1-point,1-limit) if test.endswith("_min") else (point,limit)
            record(role+"."+k,*adverse,len(a[k]))
        if k in pairs:
            diffs = [a[k][i]-b[k][i] for i in a[k]]
            harms = [max(0,d if test=="unsupported_max" else -d) for d in diffs]
            threshold = limits["unsupported_harm" if test=="unsupported_max" else "accuracy_harm"]
            record("positive_harm."+k,fmean(harms),threshold,len(a[k]),fmean(diffs))
    require(len(results)==family, "risk multiplicity drift")
    tally = Counter(x["screen"] for x in results.values())
    status = ("hold_diagnostics" if dc or dr else "point_failure" if tally["point_failure"] else
              "inconclusive" if tally["inconclusive"] else "numerical_assumptions_only")
    return dict(status=status, family=family, per_bound_alpha=alpha, counts=tally, checks=results,
                diagnostics=dict(candidate=dc,reference=dr), minimum_if_zero={str(t):ceil(log(alpha)/log1p(-t))
                for t in (.01,.02)}, deployment="withheld")
