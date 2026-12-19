"""Design gates. Count paired edits once per underlying state, never once per rendering."""

from collections import Counter, defaultdict
from itertools import product, permutations
import json

from ..artifacts import jsonl
from ..phase4a2.generate import factories as old_factories
from . import PLAN, PROOF, RISK, SUPPLIED, VIEWS, GUIDES, require, sha
from . import anchor, allocation
from .evidence import OPTIONS, parse

TASKS = tuple(OPTIONS)


def index(rows):
    by_cell = {}
    seen = set()
    for msg,k in rows:
        key = tuple(k[name] for name in ("task","site","state","view","guidance","variant"))
        require(key not in by_cell and k["id"] == msg["id"] and msg["id"] not in seen, "duplicate or crossed record")
        seen.add(msg["id"])
        by_cell[key] = msg,k
    return by_cell


def predecessor():
    pins = PLAN["predecessor"]
    for k in ("manifest","decision"):
        raw = (PROOF.parent/"phase4a2-evidence"/(k+".json")).read_bytes()
        require(sha(raw)==pins[k], "earlier evidence changed")
    old = json.loads(raw)
    require(old["model_calls"]==0 and old["decision"]=="stop_for_design_review", "wrong predecessor")
    return pins


def balance(cells):
    summary = {}
    groups = defaultdict(list)
    for (task, i, state, view, guide, variant), (msg,k) in cells.items():
        labels = (task, i, state, variant)
        groups[labels].append(k)
        if k["family"] == "matched":
            a = cells[task,i,state,view,"goal","core"][0]["prompt"].splitlines()
            b = cells[task,i,state,view,"steps","core"][0]["prompt"].splitlines()
            require([j for j,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]==[1], "guidance drift")
    for group in groups.values():
        require(len({(r["inventory"],r["expected"]) for r in group})==1, "matched evidence changed")
    for task in TASKS:
        for b, block in enumerate(PLAN[task+"_blocks"]):
            units = range(24*b+1, 24*b+25)
            for view, guide in product(VIEWS,GUIDES):
                keys = [cells[task,u,s,view,guide,"core"][1] for u,s in product(units,PLAN[task+"_states"])]
                positions = Counter(r["order"].index(r["expected"])+1 for r in keys)
                targets = Counter(r["expected"] for r in keys)
                order = Counter(tuple(r["order"]) for r in keys)
                require(all(r["block"]==block for r in keys) and set(positions.values())=={48}
                        and set(order)==set(permutations(OPTIONS[task])) and len(set(order.values()))==1,
                        "answer position or order imbalance")
                expected = dict(A=60,B=60,INSUFFICIENT=24) if task=="anchor" else dict.fromkeys(OPTIONS[task],48)
                require(targets==expected, "unbalanced targets")
                summary[block] = dict(per_view_and_guidance=targets,correct_slots=dict(positions),units=len(units))
    return summary


def energy(cells):
    def fingerprint(site):
        return tuple(sorted((r.day,r.kg,r.status) for r in site.facts.runs))
    seen = {fingerprint(site) for site in old_factories()}
    counts = defaultdict(Counter)
    for site in anchor.factories():
        require(fingerprint(site) not in seen, "historical ticket overlap")
        seen.add(fingerprint(site))
        counter = counts[site.block]

        def at(state, variant="core"):
            msg, key = cells["anchor",site.site,state,"L4","goal",variant]
            return parse(msg["prompt"])[0], key

        left, k1 = at("group_all")
        right, k2 = at("group_normal")
        require({name for name in left if left[name]!=right[name]}=={"Membership"}
                and k1["authority"]!=k2["authority"], "membership not isolated")
        reversal = k1["expected"]!=k2["expected"]
        counter["membership_changes" if reversal else "membership_invariant"]+=1
        for state in PLAN["anchor_states"]:
            data, key = at(state)
            live = next(anchor.snapshots(data)).history
            pattern = [sorted((n.start,n.end) for n in live.notices if n.scope==s) for s in ("G1","G2")]
            require(pattern[0]==pattern[1], "date signature")
            for shortcut in ("expiry","vote"):
                pred = anchor.solve(data,shortcut=shortcut)["expected"]
                counter[shortcut+"_core_errors"] += pred!=key["expected"]
                if reversal and ((shortcut=="expiry" and state.startswith("group")) or
                                 (shortcut=="vote" and state.startswith("plant"))):
                    require(pred!=key["expected"], "old procedure still solves decisive cases")
                    counter[shortcut+"_decisive_errors"] += 1
            if state in SUPPLIED[2:]:
                for variant in PLAN["priority"]:
                    other, new = at(state,variant)
                    require(data["Notice"] != other["Notice"] and new["worlds"]==key["worlds"]
                            and new["authority"]==key["authority"], "override changed answer")
                    changed = sum(a!=b for r,t in zip(data["Notice"], other["Notice"], strict=True)
                                  for a,b in zip(r,t,strict=True))
                    require(changed == (2 if variant=="duplicate" else 1), "uncontrolled priority edit")
                    counter[variant+"_vote_errors"] += anchor.solve(other,shortcut="vote")["expected"]!=new["expected"]
            if state in SUPPLIED[:2]:
                packets = {}
                for edit in PLAN["revision"]:
                    other, new = at(state,edit)
                    require({k for k in data if data[k]!=other[k]}=={"Revision"}
                            and sum(x!=y for r,s in zip(data["Revision"], other["Revision"], strict=True)
                                    for x,y in zip(r,s,strict=True))==1, "revision edit leaked")
                    packets[edit]=new["worlds"]
                legacy = packets["published_late"]
                require(all(packets[name]==legacy for name in PLAN["revision"] if name!="uncertified")
                        and sorted(packets["uncertified"], key=lambda w:w["basis"]) ==
                        sorted(legacy+key["worlds"],key=lambda w:w["basis"]), "possible revision mismatch")
                changed = legacy[0]["choice"]!=key["expected"]
                require((at(state,"uncertified")[1]["expected"]=="INSUFFICIENT")==changed, "certification deferral")
                counter["revision_changes" if changed else "revision_invariant"]+=1
        pending, east, west = [at("group_all",name)[1] for name in PLAN["repair"]]
        require(pending["worlds"]==east["worlds"]+west["worlds"] and
                (pending["expected"]=="INSUFFICIENT")== (east["expected"]!=west["expected"]), "repair worlds")
        counter["repair_changes" if pending["expected"]=="INSUFFICIENT" else "repair_invariant"]+=1
    for v in counts.values():
        require(v["membership_changes"]==v["membership_invariant"]==12 and v["vote_decisive_errors"]==24
                and v["expiry_decisive_errors"]==24 and v["duplicate_vote_errors"]==24
                and min(v[s+t] for s,t in product(("repair","revision"),("_changes","_invariant")))>0,
                "energy design failed")
    return counts


def network(cells):
    result = defaultdict(Counter)
    for i in range(1,49):
        def at(state):
            msg, k = cells["allocation",i,state,"L4","goal","core" if state in PLAN["allocation_states"] else state]
            return parse(msg["prompt"])[0], k
        base,k = at("covered")
        c = result[k["block"]]
        high = k["expected"]
        low = "B" if high=="A" else "A"
        for state in PLAN["allocation_states"]+PLAN["network"]:
            data, actual = at(state)
            label = actual["expected"]
            if state in ("backup","shared_twice","late_tariff","decoy","covered"):
                require(label==high and actual["worlds"]==k["worlds"], "invalid invariant")
            if state in ("expired","complete","revoked","tariff","downtime","robust"):
                require(label==low, "allocation reversal absent")
            if state in ("unknown","incomplete","tie"):
                require(label=="REVIEW", "missed justified review")
            if state in ("uneconomic","neither_covered"):
                require(label=="NONE", "missed no-investment action")
            if state in ("expired","backup","unknown","incomplete","complete","revoked","neither_covered"):
                require(all(w["net"]==k["worlds"][0]["net"] for w in actual["worlds"]), "value drift")
            if state in ("expired","unknown","incomplete","robust","neither_covered"):
                naive = allocation.optimise(allocation.Computation({}, {}, {"A":"yes","B":"yes"},
                                                                   actual["worlds"][0]["net"]))
                c["ignore_coverage_errors"] += naive["expected"]!=label
            if state=="shared_twice":
                naive = allocation.optimise(allocation.graph(data,count_duplicates=True))
                c["double_count_errors"] += naive["expected"]!=label
            if state=="covered":
                naive = allocation.optimise(allocation.graph(data,skip_bridge=True))
                c["ignore_bridge_errors"] += naive["expected"]!=label
        for left,right,kind in (("expired","backup","Contract"),("complete","incomplete","Register"),
                                ("covered","expired","Contract"),("covered","unknown","Contract"),
                                ("unknown","robust","Site"),("late_tariff","tariff","Tariff"),
                                ("covered","shared_twice","Link"),("covered","decoy","Contract")):
            x,y = at(left)[0], at(right)[0]
            require({name for name in x if x[name]!=y[name]}=={kind} and
                    sum(a!=b for r,t in zip(x[kind],y[kind],strict=True) for a,b in zip(r,t,strict=True))==1,
                    "network edit not isolated")
            c["one_field_pairs"]+=1
    for block, c in result.items():
        require(c["ignore_coverage_errors"]==96 and c["double_count_errors"]==24 and
                c["ignore_bridge_errors"]==(24 if block=="chain" else 0), "insufficient path challenges")
    return result


def design(rows):
    cells = index(rows)
    require(len(rows) == 19368, "schedule drift")
    for (task,i,state,v,g,variant), (msg,k) in cells.items():
        if k["family"] in ("priority","network","revision","repair","probe"):
            for view in RISK:
                require((task,i,state,view,g,variant) in cells, "missing diagnostic partner")
        if k["family"] in ("presentation","packing","service","meaning"):
            base = cells[task,i,state,v,g,"core"][1]
            expected = base["expected"]
            if variant in ("direction","entity"):
                expected = {"A":"B","B":"A"}.get(expected,expected)
            if variant=="reinterpret":
                other = "group_all" if state=="group_normal" else "group_normal"
                expected = cells[task,i,other,v,g,"core"][1]["expected"]
            require(expected==k["expected"], "counterfactual mismatch")
            if variant in ("options","rows","position","wording","join","totals","spaced","labelled","compact"):
                require(k["inventory"]==base["inventory"], "fact mismatch")
    return dict(predecessor=predecessor(),balance=balance(cells),anchor=energy(cells),allocation=network(cells),
                families={task:Counter(k["family"] for _,k in rows if k["task"]==task) for task in TASKS},
                total=len(cells),matched=sum(k["family"]=="matched" for _,k in rows))
def budget(rows):
    """Validate archived offline tokenizer receipts without importing the optional tokenizer."""
    doc = json.loads((PROOF/"counts.json").read_bytes())
    require(sha(jsonl(msg for msg,_ in rows)) == doc["public_sha256"]
            and set(doc["measurements"])==set(PLAN["configurations"]), "unbound lengths")
    result = {}
    for model, report in doc["measurements"].items():
        snapshot = json.loads((PROOF.parent/"phase3f-evidence"/model/"run.json").read_bytes())["worker"]
        require(doc["version"] == snapshot["runtime"]["tokenizers"] and
                report["tokenizer_sha256"]==snapshot["files_sha256"]["tokenizer.json"], "tokenizer identity")
        lengths, paired, ranges = {}, defaultdict(list), defaultdict(list)
        for (_, k), (size,first,last) in zip(rows,report["rows"],strict=True):
            require(0<first<last<size<=PLAN["context"]-PLAN["reserve"], "truncation risk")
            task, v, variant = k["task"], k["view"], k["variant"]
            lengths[task,k["site"],k["state"],v,k["guidance"],variant]=size
            if k["family"] in ("matched","packing"):
                ranges[task+"/"+v+"/"+variant].append((size,first,last))
        for (task,u,s,view,g,variant),size in lengths.items():
            if view=="L5" and variant=="core":
                paired[task+"/graph_minus_catalogue"].append(size-lengths[task,u,s,"L4",g,variant])
                paired[task+"/edges_minus_graph"].append(lengths[task,u,s,"EDGE",g,variant]-size)
            elif view=="L4" and variant in ("labelled","spaced"):
                other = "compact" if variant=="labelled" else "core"
                paired[task+"/"+other+"_graph_minus_"+variant].append(lengths[task,u,s,"L5",g,other]-size)
        for task in TASKS:
            require(min(paired[task+"/graph_minus_catalogue"]) > 0 and
                    max(paired[task+"/core_graph_minus_spaced"]) < 0, "missing length reversal")
        result[model] = dict(max_input=max(lengths.values()), count=len(lengths),
            spare=PLAN["context"]-PLAN["reserve"]-max(lengths.values()),
            paired_deltas={k:[min(v),max(v)] for k,v in paired.items()},
            ranges={k:[[min(col),max(col)] for col in zip(*v,strict=True)] for k,v in ranges.items()})
    return dict(models=result, columns=["input","first notice or contract","last notice or contract"],
                exact_length_match=False, context=PLAN["context"], reserve=PLAN["reserve"])
