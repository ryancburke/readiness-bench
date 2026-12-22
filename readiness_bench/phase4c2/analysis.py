"""Preserve original scores. Keep supplemental components, pairs and order trials separate."""

from collections import Counter, defaultdict
from itertools import product

from ..phase4c1 import PLAN as PARENT
from ..phase4c1.analysis import estimate, implied, score as original_score, unit_order
from ..phase4c1a.contrasts import PAIRS
from ..phase4c1a.rehearsal import component_grade, exposure
from . import MODELS, PLAN, TOTAL, VIEWS, WORDS, require

BASE = PLAN["baseline"]
ARMS = {m: f"mock{j}" for j, m in enumerate(MODELS, 1)}
EDGES = {t: [e for e in edges if e.mechanism in ("certification", "installation")]
         for t, edges in PAIRS.items()}
CORE = {"anchor": [("group_all", "plant_all"), ("group_normal", "plant_normal"),
                   ("group_all", "group_normal"), ("plant_all", "plant_normal")],
        "allocation": [("covered", "expired"), ("unknown", "robust"), ("covered", "backup")]}


def anonymise(tree):
    if not isinstance(tree, dict):
        return tree
    return {"/".join(ARMS.get(x, x) for x in k.split("/")): anonymise(v) for k,v in tree.items()}


def original(keys, replies):
    pairs = [(None,k) for k in keys if "family" not in k]
    subset = {(m,k["id"]): replies[m,k["id"]] for _,k in pairs for m in MODELS}
    out = original_score(pairs, subset)
    require(out["direct_outcomes"].total() == 2688, "core denominator")
    signs = {}
    for group in ("supplied", "missing", "conflict", "allocation"):
        for m in MODELS:
            for name in (["gain"] if m == BASE else ["gain","baseline_gain_minus_other","other_L2_minus_baseline_L4"]):
                values = []
                for w in WORDS:
                    section = out["sections"][group+"/"+w]
                    estimate_row = section["gains"][m] if name == "gain" else section["paired"][m][name]
                    values.append(estimate_row["mean_pp"])
                signs["/".join([group,m,name])] = dict(by_wording=dict(zip(WORDS, values)),
                                                      opposite_signs=min(values) < 0 < max(values))
    out["directions"] = signs
    return anonymise(out)


def change(a, b):
    """Retain directions even for equally graded awards. Invalid actions cannot agree."""
    left, right = a["action"], b["action"]
    x, y = int(a["grade"] == "correct"), int(b["grade"] == "correct")
    missing = left is None or right is None
    return dict(delta=y-x, both=x*y, neither=(1-x)*(1-y), only_left=x*(1-y), only_right=y*(1-x),
                unavailable=int(missing), changed=int(not missing and left != right),
                grade=[a["grade"],b["grade"]], risk=[a["risk"],b["risk"]], actions=[left,right])


def order_trials(orders, outcomes, keys):
    rows = []
    for (m, anchor), grid in orders.items():
        key = keys[anchor]
        grid[False, False] = anchor
        require(set(grid) == set(product((False,True),repeat=2)), "incomplete order factorial")
        cells = {p: outcomes[m, ident] for p, ident in grid.items()}
        names = ["00","01","10","11"]
        flags = [int(cells[p]["grade"] == "correct") for p in sorted(cells)]
        moves = {}
        for fixed in (0,1):
            moves["candidate_at_options_"+str(fixed)] = change(cells[0,fixed],cells[1,fixed])
            moves["options_at_candidate_"+str(fixed)] = change(cells[fixed,0],cells[fixed,1])
        rows.append(dict(arm=ARMS[m], family="site" if key["kind"] == "direct" else "verified",
                         task=key["task"], anchor=anchor, cells=dict(zip(names, (grid[p] for p in sorted(grid)))),
                         hits=dict(zip(names,flags)), all_four=all(flags),
                         interaction=flags[3]-flags[2]-flags[1]+flags[0], changes=moves))
    require(Counter((r["family"],r["task"]) for r in rows) ==
            {("site","allocation"):384, ("verified","anchor"):96, ("verified","allocation"):96},
            "order families pooled or lost")
    return rows


def evidence(direct, keys, outcomes):
    """Compare original anchors with the same unit's retained counterfactuals."""
    detail, gains, triples, core_pairs = [], [], [], []
    counts = defaultdict(Counter)
    for m, t, word in product(MODELS, EDGES, WORDS):
        arm = ARMS[m]
        for edge in EDGES[t]:
            differences = []
            for block, view, kind in product(PARENT["blocks"][t], VIEWS, ("changed", "stable")):
                counts[arm,block,edge.name,view,word,kind] = Counter(scheduled=0)
            for i in unit_order(t):
                both = []
                for view in VIEWS:
                    a, b = [direct[m,t,i,s,view,word] for s in (edge.left,edge.right)]
                    block = keys[a]["block"]
                    kind = "changed" if keys[a]["expected"] != keys[b]["expected"] else "stable"
                    delta = change(outcomes[m,a], outcomes[m,b])
                    detail.append(dict(arm=arm, block=block, unit=i, view=view, wording=word, pair=edge.name,
                                       truth=kind, left=a, right=b, **delta))
                    row = counts[arm,block,edge.name,view,word,kind]
                    row["scheduled"] += 1
                    for f in ("both","neither","only_left","only_right","changed","unavailable"):
                        row[f] += delta[f]
                    both.append(delta["both"])
                differences.append(both[1]-both[0])
            gains.append(dict(arm=arm, task=t, wording=word, pair=edge.name,
                              gains=differences.count(1), losses=differences.count(-1),
                              **estimate(t,tuple(differences))))
        for i, view in product(unit_order(t), VIEWS):
            def hit(state):
                return outcomes[m,direct[m,t,i,state,view,word]]["grade"] == "correct"
            if t == "allocation":
                triples.append(dict(arm=arm, unit=i, view=view, wording=word,
                                    all_three=all(hit(s) for s in PLAN["focus"][t])))
            for a,b in CORE[t]:
                left, right = [direct[m,t,i,s,view,word] for s in (a,b)]
                core_pairs.append(dict(arm=arm, unit=i, block=keys[left]["block"], view=view, wording=word,
                                       pair=a+"/"+b, left=left,right=right,
                                       reversing=keys[left]["expected"] != keys[right]["expected"],
                                       **change(outcomes[m,left],outcomes[m,right])))
    require(len(detail) == len(core_pairs) == 1344 and len(triples) == 192, "paired denominator")
    summary = {"/".join(k): dict(v, rate=v["both"]/v["scheduled"] if v["scheduled"] else None)
               for k,v in counts.items()}
    return dict(supplement=detail, by_block=summary, paired_gains=gains, installation=triples,
                original_pairs=core_pairs)


def diagnostics(probes, direct, outcomes, replies, keys):
    rows = []
    for (m, version, t, i, s, view), pair in probes.items():
        action = None
        if set(pair) == {"authority","amounts"}:
            values = [replies[m,pair[k]] for k in ("authority","amounts")]
            if all(x.state == "completed" for x in values):
                action = implied(t, *(x.text for x in values))
        ids = {w: direct[m,t,i,s,view,w] for w in WORDS}
        expected = keys[ids[WORDS[0]]]["expected"]
        rows.append(dict(arm=ARMS[m], source=version, task=t, unit=i, state=s, view=view, ids=pair,
                         grades={kind: outcomes[m,ident]["grade"] for kind,ident in pair.items()},
                         direct_ids=ids, direct={w: outcomes[m,x]["grade"] for w,x in ids.items()},
                         implied=action, implied_correct=None if action is None else action == expected))
    return rows


def score(keys, replies):
    """Test fixtures only. A complete grid is mandatory even for explicit missing-state fixtures."""
    by_id = {k["id"]: k for k in keys}
    require(len(keys) == len(by_id) and len(replies) == TOTAL and
            set(replies) == set(product(MODELS,by_id)), "missing or extra response slot")
    outcomes, direct, presentations = {}, {}, {}
    orders, probes = defaultdict(dict), defaultdict(dict)
    for m, k in product(MODELS, keys):
        ident, t, i, s, v, w = (k[f] for f in ("id","task","site","state","view","wording"))
        reply = replies[m,ident]
        if k["kind"] in ("authority","amounts"):
            version = "supplement" if "family" in k else "original"
            pair = probes[m,version,t,i,s,v]
            require(k["kind"] not in pair, "duplicate component")
            pair[k["kind"]] = ident
            outcomes[m,ident] = dict(grade=component_grade(k,reply))
            continue
        outcomes[m,ident] = exposure(k,reply)
        orientation = k.get("mirror",False), k.get("option_flip",False)
        presentations[m,t,i,s,k["kind"],v,orientation,w] = ident
        if k.get("core_anchor"):
            grid = orders[m,k["core_anchor"]]
            require(any(orientation) and orientation not in grid, "duplicate order cell")
            grid[orientation] = ident
        elif k["kind"] == "direct":
            direct[m,t,i,s,v,w] = ident

    transitions = []
    def add(axis, m, a, n, b):
        transitions.append(dict(axis=axis, before=ARMS[m], left=a, after=ARMS[n], right=b,
                                **change(outcomes[m,a],outcomes[n,b])))
    for (m,t,i,s,kind,v,flip,w), ident in presentations.items():
        if w == "original":
            add("wording",m,ident,m,presentations[m,t,i,s,kind,v,flip,"alternate"])
        if v == "L2":
            add("view",m,ident,m,presentations[m,t,i,s,kind,"L4",flip,w])
            if m != BASE:
                add("substitution",BASE,presentations[BASE,t,i,s,kind,"L4",flip,w],m,ident)
    require(len(outcomes) == TOTAL and len(direct) == 4224 and len(presentations) == 6144, "lost actions")
    return dict(source="MOCK_ONLY", empirical=False, original=original(keys,replies),
                outcomes={ARMS[m]+"/"+i: x for (m,i),x in outcomes.items()},
                transitions=transitions, orders=order_trials(orders,outcomes,by_id),
                components=diagnostics(probes,direct,outcomes,replies,by_id),
                pairs=evidence(direct,by_id,outcomes))
