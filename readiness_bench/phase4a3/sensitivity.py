"""Conditional paired cost rehearsal. These are synthetic faults and unvalidated unit prices."""

from collections import defaultdict
import json
from pathlib import Path
from statistics import fmean
import argparse

from ..artifacts import json_bytes, jsonl
from . import PROOF, require, stream
from .economics import C, costs_by_unit, paired_loss
from .scoring import score, simulate


def indices(cells, task):
    groups = defaultdict(list)
    for i in range(1,49):
        def ticket(state):
            return cells[task,i,state,"L4","goal","core"][1]
        answer = lambda s: ticket(s)["expected"]
        if task=="anchor":
            stratum = (ticket("group_all")["block"],answer("group_all"),answer("group_normal"))
        else:
            stratum = (ticket("covered")["block"],answer("covered"))
        groups[stratum].append(i)
    rng = stream("cost-resampling",task)
    for _ in range(2000):
        yield tuple(i for g in groups.values() for i in rng.choices(g,k=len(g)))


def sensitivity(rows):
    oracle = score(rows,jsonl(simulate(rows)))
    results = {}
    share = C["anchor_share"]
    indices_by_task = {t:list(indices(oracle.cells,t)) for t in ("anchor","allocation")}
    reference = costs_by_unit(oracle,"L4")
    for mode in ("none","repair","coverage","lost_slot","outages"):
        candidate = score(rows,jsonl(simulate(rows,mode)))
        costs = costs_by_unit(candidate,"L2")
        delta = {t:{i:v-reference[t][i] for i,v in group.items()} for t,group in costs.items()}
        mean = share*fmean(delta["anchor"].values())+(1-share)*fmean(delta["allocation"].values())
        differences = sorted(share*fmean(delta["anchor"][i] for i in a)+
                             (1-share)*fmean(delta["allocation"][i] for i in b)-mean
                             for a,b in zip(indices_by_task["anchor"],indices_by_task["allocation"],strict=True))
        point = paired_loss(candidate,oracle)["extra_cost"]
        results[mode] = {n:dict(point=value,percentiles=[round(value+differences[j],6) for j in (49,1949)],
                                degenerate=differences[0]==differences[-1]) for n,value in point.items()}
    require(results["none"]["1000"]["degenerate"] and not results["repair"]["1000"]["degenerate"],
            "resampling failed")
    return dict(purpose="MOCK paired site costs under assumed new deployment. No observed price or performance.",
                units="manual reviews per decision, candidate minus reference",draws=2000, scenarios=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder=parser.parse_args().folder
    manifest=json.loads((PROOF/"manifest.json").read_bytes())
    from . import sha
    records=[]
    for name in ("prompts.jsonl","private/key.jsonl"):
        raw=(folder/name).read_bytes()
        require(sha(raw)==manifest["files"][name], "unverified cost input")
        records.append(map(json.loads,raw.splitlines()))
    result=json_bytes(sensitivity(list(zip(*records,strict=True))),pretty=True)
    require(result==(PROOF/"sensitivity.json").read_bytes(),"sensitivity receipt drift")
    print(result.decode(),end="")
