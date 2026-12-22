"""Post-freeze technical review. Read only the pinned synthetic package. No worker."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random
import sys

from readiness_bench.phase4c1.analysis import Mock
from readiness_bench.phase4c2 import MODELS, PLAN, require
from readiness_bench.phase4c2.__main__ import assess
from readiness_bench.phase4c2.analysis import score
from readiness_bench.phase4c2.freeze import PRIVATE, PUBLIC, SLOTS

TASKS = ("anchor", "allocation")
VIEWS = ("L2", "L4")
WORDS = ("original", "alternate")


def position_checks(cells, keys, slots):
    """Count once per unit-state. Paired presentations must have the same records and answers."""
    def position(key):
        return key["order"].index(key["expected"]) + 1

    variants = defaultdict(dict)
    for (task, i, state, view, word), (prompt, key) in cells.items():
        variants[task,i,state][view,word] = (prompt,key)
    require(len(variants) == 264, "state count")
    for group in variants.values():
        reference, item = group["L2","original"]
        for v,w in product(VIEWS,WORDS):
            text, key = group[v,w]
            require(all(item[f] == key[f] for f in ("expected","order","inventory","worlds")), "target drift")
            require(text.split("\nRecords Table\n")[1] == reference.split("\nRecords Table\n")[1],
                    "records or options drift")
            require(text.split("\n",1)[1] == group[v,"original"][0].split("\n",1)[1], "wording spill")
            require(text.splitlines()[0] == group["L2",w][0].splitlines()[0], "question drift")

    offsets = {(s["model"],s["id"]): tuple(s[f] for f in ("input_tokens","first_record","directive"))
               for s in slots}
    shifts = {}
    for model, t in product(MODELS,TASKS):
        deltas = Counter()
        for (task,_,_), group in variants.items():
            if task != t:
                continue
            for w in WORDS:
                a,b = [offsets[model,group[v,w][1]["id"]] for v in VIEWS]
                delta = tuple(y-x for x,y in zip(a,b,strict=True))
                require(len(set(delta)) == 1, "unequal shifts")
                deltas[delta[0]] += 1
        require(len(deltas) == 1, "unexpected shift variation")
        shifts[model+"/"+t] = dict(tokens=next(iter(deltas)), matched=deltas.total())

    changed, middle = [], Counter()
    for (t,i,s), group in sorted(variants.items()):
        if t != "anchor" or not s.startswith("group_"):
            continue
        before = group["L2","original"][1]
        after = variants[t,i,s.replace("group_", "late_")]["L2","original"][1]
        require(before["order"] == after["order"], "different option orders")
        switch = before["expected"] != after["expected"]
        name = "switch" if switch else "stable"
        middle[name+"_total"] += 1
        middle[name+"_middle_after"] += int(position(after) == 2)
        middle[name+"_middle_both"] += int(position(before) == position(after) == 2)
        if switch:
            changed.append(dict(unit=i, rule=s.split("_")[1], before=position(before), after=position(after)))
    by_id = {k["id"]: k for k in keys}
    moves = defaultdict(Counter)
    for k in keys:
        if k.get("option_flip") and not k["mirror"]:
            base = by_id[k["core_anchor"]]
            require(k["order"] == base["order"][::-1] and k["expected"] == base["expected"], "wrong reversal")
            row = moves[k["family"]+"/"+k["task"]]
            row["targets"] += 1
            row["target_moves"] += int(position(k) != position(base))
    return dict(unit_states=len(variants), paired_view_shifts=shifts, delayed_switches=changed,
                middle_option=middle, option_reversal_at_original_candidate_order=moves)


def resamples(task, ids):
    # Independent stream reconstruction, indexed by unit identity. Do not call the production estimator.
    prefix = "3dd0861080f48c6c8148a9d13fa8478aa1014680/phase4c1-development-v1/43101/bootstrap/"
    rng = Random(sha256((prefix+task).encode()).hexdigest())
    groups = [ids[:6],ids[6:]]
    return [[rng.choice(g) for g in groups for _ in range(6)] for _ in range(2000)]


def score_checks(keys):
    """Unequal scripted outcomes expose swapped signs or pooling hidden by identical mock arms."""
    raw, hits = {}, {}
    sites = {t: sorted({k["site"] for k in keys if k["task"] == t}) for t in TASKS}
    samples = {t: resamples(t,sites[t]) for t in TASKS}
    for model,key in product(MODELS,keys):
        # A fixed error mask per anonymous mock arm. Never send a reference to the text responder.
        trial = int(sha256((model + "/" + key["id"]).encode()).hexdigest()[:8],16)
        ok = int(trial % 5 < MODELS.index(model) + 1)
        raw[model,key["id"]] = Mock(key["expected"] if ok else "?")
        if key.get("family",key["kind"]) == "direct":
            hits[model,key["task"],key["site"],key["state"],key["view"],key["wording"]] = ok
    out = score(keys,raw)
    counts = Counter()

    def check(task, values, n, result, name):
        observed = sum(values.values())
        sampled = sorted(sum(values[i] for i in draw) for draw in samples[task])
        expected = [round(100*x/(12*n),6) for x in (observed,sampled[49],sampled[1949])]
        actual = [result["mean_pp"],*result["interval_pp"]]
        require(actual == expected, f"incorrect {name} estimate or paired interval")
        counts[name] += 1

    groups = {"supplied": ("anchor",["group_all","group_normal","plant_all","plant_normal"]),
              "missing": ("anchor",["missing"]), "conflict": ("anchor",["conflict"]),
              "allocation": ("allocation",["covered","expired","unknown","uneconomic","backup",
                                            "incomplete","robust","neither_covered"])}
    for g,word in product(groups,WORDS):
        t,states = groups[g]
        section = out["original"]["sections"][g+"/"+word]
        totals = {(m,v,i): sum(hits[m,t,i,s,v,word] for s in states)
                  for m,v,i in product(MODELS,VIEWS,sites[t])}
        for j,m in enumerate(MODELS,1):
            arm = "mock"+str(j)
            for view in VIEWS:
                check(t,{i: totals[m,view,i] for i in sites[t]},len(states),
                      section["cells"][arm+"/"+view],"core_cell")
            diff = {i: totals[m,"L4",i]-totals[m,"L2",i] for i in sites[t]}
            check(t,diff,len(states),section["gains"][arm],"view_gain")
            if m == "4b":
                continue
            target = section["paired"][arm]
            interaction = {i: totals["4b","L4",i]-totals["4b","L2",i]-diff[i] for i in sites[t]}
            substitution = {i: totals[m,"L2",i]-totals["4b","L4",i] for i in sites[t]}
            check(t,interaction,len(states),target["baseline_gain_minus_other"],"difference_of_gains")
            check(t,substitution,len(states),target["other_L2_minus_baseline_L4"],"substitution")
    for row in out["pairs"]["paired_gains"]:
        t,w = row["task"],row["wording"]
        m = MODELS[int(row["arm"][-1])-1]
        a,b = row["pair"].split("/")
        joint = {(i,v): hits[m,t,i,a,v,w]*hits[m,t,i,b,v,w] for i,v in product(sites[t],VIEWS)}
        check(t,{i: joint[i,"L4"]-joint[i,"L2"] for i in sites[t]},1,row,"joint_gain")
    require(counts.total() == 200, "missing contrasts")
    return counts


def planning(keys):
    """Arithmetic sensitivities under hypothetical assumptions only. No timing data collected."""
    n = Counter(k["kind"] for k in keys)
    require(n == {"verified":192,"direct":1344,"authority":216,"amounts":312}, "projection weights")
    candidate = PLAN["proposed_preflight"]
    total = candidate["cycles"]*sum(candidate["per_cycle"].values())*len(MODELS)
    normal = total - candidate["cycles"]*candidate["per_cycle"]["cap"]*len(MODELS)
    seconds = PLAN["limits"]["block_ms"]/1000
    allowance = 1+candidate["extra_time_percent"]/100
    thresholds = {str(h): round((seconds/allowance-h)/n.total(),6) for h in (0,300,600)}
    tails = {str(r): round(100*(1-r/1_000_000)**PLAN["total"],3) for r in (1,10,100,1000)}
    return dict(weights=n, proposed_total=total, nonstress_calls=normal, nonstress_per_config=normal//len(MODELS),
                maximum_mean_request_seconds_by_overhead_seconds=thresholds,
                hypothetical_completion_percent_by_stopping_events_per_million=tails)


def review(folder):
    files = assess(folder)
    messages,keys,slots = [list(map(json.loads,files[p].splitlines())) for p in (PUBLIC,PRIVATE,SLOTS)]
    cells = {(k["task"],k["site"],k["state"],k["view"],k["wording"]):(msg["prompt"],k)
             for msg,k in zip(messages,keys,strict=True) if k.get("family",k["kind"]) == "direct"}
    return dict(source="offline technical review and synthetic checks only", model_calls=0,
                inherited_hold=json.loads(files["decision.json"])["status"],
                order=position_checks(cells,keys,slots), checked_estimates_and_intervals=score_checks(keys),
                planning=planning(keys))


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])),indent=2,sort_keys=True))
