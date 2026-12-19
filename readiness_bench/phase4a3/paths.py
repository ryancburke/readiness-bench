"""Post hoc path-dependence check. Derived controls only, outside the locked schedule."""

from collections import Counter
import json

from ..artifacts import json_bytes
from . import PROOF, VIEWS, require
from .evidence import render
from .panel import resolve
from .portfolio import display, portfolios, source


def edit(unit):
    """Permute two endpoint values, preserving all other columns and the endpoint multiset."""
    data, original = source(unit, "covered")
    _, expired = source(unit, "expired")
    date = int(data["Plan"][0][1])
    terminal = "Bridge" if "Bridge" in data else "Route"
    active = {k for _,k,a,b,p,status in data["Contract"]
              if int(a)<=date<int(b) and int(p)<=date and status=="active"}
    mapping = {c:f for _,c,f,a,b in data.get("Bridge",()) if int(a)<=date<int(b)}
    endpoints = {}
    for site,asset,*_ in data["Site"]:
        endpoints[site] = {mapping.get(c,c) for _,x,c,a,b in data["Route"]
                           if asset==x and int(a)<=date<int(b)}
    high = unit.high
    low = "B" if high=="A" else "A"
    [covered] = endpoints[high] & active
    [other_live] = endpoints[low] & active
    [other_inactive] = endpoints[low] - active
    for target,expected in ((other_live,original),(other_inactive,expired)):
        switch = {covered:target, target:covered}
        links = tuple((i,s,switch.get(k,k),a,b) for i,s,k,a,b in data[terminal])
        differences = [(x,y) for x,y in zip(data[terminal],links,strict=True) if x!=y]
        require(len(differences)==2 and Counter(r[2] for r in links)==Counter(r[2] for r in data[terminal]),
                "path intervention changed endpoints")
        yield terminal, data, dict(data,**{terminal:links}), original, expected, differences


def audit():
    totals = {"direct":Counter(),"chain":Counter()}
    examples = []
    for unit in portfolios():
        for kind,before,after,source_key,expected,diff in edit(unit):
            for view in VIEWS:
                d,v,style,result = resolve(render(after,view,display(unit)))
                require(v==view and result==expected and d==after, "wrong decision after path-only edit")
                require(all(d[name]==before[name] for name in before if name!=kind), "non-path mutation")
            change = source_key["expected"]!=expected["expected"]
            totals[unit.block]["changed" if change else "invariant"]+=1
            if unit.site in (1,25):
                examples.append(dict(portfolio=unit.site,table=kind,edits=diff,
                                     before=source_key["expected"],after=expected["expected"]))
    require(all(v=={"changed":24,"invariant":24} for v in totals.values()), "unbalanced swaps")
    return dict(purpose="Exposed path edits only. Outside the scored schedule.", examples=examples,
                pairs=totals, edited_presentations=96*len(VIEWS), model_calls=0)


if __name__=="__main__":
    result=json_bytes(audit(),pretty=True)
    require(result==(PROOF/"path-checks.json").read_bytes(),"path receipt mismatch")
    print(result.decode(),end="")
