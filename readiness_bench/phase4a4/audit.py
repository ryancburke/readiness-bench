"""Falsification on public records. Count underlying paired cases once, after checking every view."""

from collections import Counter, defaultdict
from itertools import product
import json

from ..artifacts import jsonl
from ..phase4a3 import anchor, audit as prior
from ..phase4a3.evidence import SCHEMA, parse, rows as records
from . import GUIDES, PLAN, PREVIOUS, PROOF, RISK, TASKS, UNITS, VERSION, VIEWS, require, sha
from .panel import N_CORE, N_MECHANISM, N_TOTAL, mechanism

PLANT = ("core", *PLAN["plant_cross"])


def changed(left, right, table, column, n):
    require(left.keys() == right.keys() and {k for k in left if left[k] != right[k]} == {table},
            f"non-isolated edit to {table}")
    fields = [field for a, b in zip(left[table], right[table], strict=True)
              for field, x, y in zip(SCHEMA[table], a, b, strict=True) if x != y]
    require(fields == [column]*n, f"wrong intervention {table}.{column}")


def at(cells, task, unit, state, variant="core"):
    msg, k = cells[task, unit, state, "L4", "goal", variant]
    return parse(msg["prompt"])[0], k


def active(data):
    h = next(anchor.snapshots(data)).history
    labels = {n.scope: n.rule for n in h.notices if n.start <= h.report < n.end}
    other = "G2" if h.parent == "G1" else "G1"
    return labels["P1"], labels[h.parent], labels[other]


def choose_frequency(data, rare):
    """Retain the complete computation except for basis selection. Break equal counts with gross."""
    counts = Counter(r[3] for r in data["Revision"])
    selected = min(("gross", "net"), key=lambda b: counts[b] if rare else -counts[b])
    release = records(("V1", "I1", "EnergyOffice", selected, 1, 45, 1, "certified"))
    return anchor.solve(dict(data, Revision=release))["expected"]


def energy(cells):
    results = defaultdict(Counter)
    for i in UNITS:
        def get(state, v="core"):
            return at(cells, "anchor", i, state, v)
        x, all_key = get("group_all")
        y, normal_key = get("group_normal")
        c = results[all_key["block"]]
        require({t for t in x if x[t] != y[t]} == {"Membership"}, "membership isolation")
        actions = {"ALL": all_key["expected"], "NORMAL": normal_key["expected"]}
        decisive = len(set(actions.values())) == 2
        c["membership_flip" if decisive else "membership_stable"] += 1
        for data, key in ((x, all_key), (y, normal_key)):
            wrong = anchor.solve(data, shortcut="expiry")["expected"] != key["expected"]
            require(wrong or not decisive, "expiry vote escaped")
            c["expiry_errors"] += wrong
        backgrounds = set()
        for v in PLANT:
            a, ka = get("plant_all", v)
            b, kb = get("plant_normal", v)
            changed(a, b, "Notice", "rule", 1)
            require((ka["expected"] != kb["expected"]) == decisive, "plant sensitivity")
            c["plant_flip" if decisive else "plant_stable"] += 1
            for data, k in ((a, ka), (b, kb)):
                local, parent, other = active(data)
                backgrounds.add((local, parent, other))
                require(k["authority"] == "PLANT_"+local and k["expected"] == actions[local],
                        "wrong governing rule")
                for name, copy in (("parent", parent), ("borrow", other)):
                    c[name+"_authority_errors"] += copy != local
                    c[name+"_action_errors"] += actions[copy] != k["expected"]
                vote = anchor.solve(data, shortcut="vote")["expected"]
                c["vote_errors"] += vote != k["expected"]
                if v == "core":
                    c["core_borrow_errors"] += actions[other] != k["expected"]
                    for edit in PLAN["plant_cross"] + PLAN["priority"]:
                        alt, answer = get(k["state"], edit)
                        require(alt["Notice"] != data["Notice"] and k["worlds"] == answer["worlds"]
                                and k["authority"] == answer["authority"], "override invariance")
                        if edit in PLAN["plant_cross"]:
                            changed(data, alt, "Notice", "rule", 2 if edit == "both_groups" else 1)
                            want = (local, *(next(z for z in actions if z != r) if edit in (which, "both_groups")
                                              else r for which, r in (("parent", parent), ("unrelated", other))))
                            require(active(alt) == want, "wrong background swapped")
                        if edit == "duplicate":
                            c["duplicate_vote_errors"] += anchor.solve(alt, shortcut="vote")["expected"] != k["expected"]
        require(backgrounds == set(product(actions, repeat=3)), "incomplete authority cube")
        c["crossed_factories"] += 1

        counts = Counter(r[3] for r in x["Revision"])
        basis = all_key["worlds"][0]["basis"]
        rank = 2*counts[basis] - len(x["Revision"])
        c["minority" if rank < 0 else "majority" if rank > 0 else "tied"] += 1
        c["records_"+str(len(x["Revision"]))] += 1
        c[basis] += 1
        for state in PLAN["anchor"][:2]:
            base, key = get(state)
            alternatives = {}
            edits = dict(published_late="published", draft="status", future_start="start",
                         uncertified="status", expired_revision="end")
            for edit, field in edits.items():
                alt, answer = get(state, edit)
                changed(base, alt, "Revision", field, 1)
                alternatives[edit] = answer
            fallback = alternatives["published_late"]
            pending = alternatives["uncertified"]
            require(all(v["worlds"] == fallback["worlds"] for n, v in alternatives.items() if n != "uncertified")
                    and pending["worlds"] == sorted(key["worlds"]+fallback["worlds"], key=lambda w: w["basis"]),
                    "revision completions")
            flip = key["expected"] != fallback["expected"]
            require(flip == (pending["expected"] == "INSUFFICIENT"), "approval uncertainty")
            c["revision_flip" if flip else "revision_stable"] += 1
            for method in ("minority", "majority"):
                guess = choose_frequency(base, method == "minority")
                wrong = guess != key["expected"]
                c[method+"_core_errors"] += wrong
                # Both inputs have identical histograms, even when the authoritative basis changes.
                errors = wrong + (guess != fallback["expected"])
                require(not flip or errors == 1, "frequency method escaped decisive pair")
                c[method+"_paired_errors"] += errors
        pending, east, west = [get("group_all", v)[1] for v in PREVIOUS["repair"]]
        require(pending["worlds"] == east["worlds"]+west["worlds"] and
                (pending["expected"] == "INSUFFICIENT") == (east["expected"] != west["expected"]), "repair")
        c["repair_flip" if pending["expected"] == "INSUFFICIENT" else "repair_stable"] += 1
    for c in results.values():
        require(c["crossed_factories"] == 24 and c["plant_flip"] == c["plant_stable"] == 48
                and c["borrow_authority_errors"] == c["parent_authority_errors"] == 96
                and c["borrow_action_errors"] == c["parent_action_errors"] == c["vote_errors"] == 48
                and c["core_borrow_errors"] == c["duplicate_vote_errors"] == 12, "authority design")
        require(all(c[k] == 8 for k in ("records_3", "records_4", "records_5", "minority", "majority", "tied"))
                and c["gross"] == c["net"] == 12 and min(c[m+"_"+effect] for m, effect in
                    product(("revision", "repair"), ("flip", "stable"))) > 0
                and min(c["minority_core_errors"], c["majority_core_errors"]) > 0, "version balance")
    return results


def count_only(data, gap):
    """4A.3 adversary. Discard Link, Route and Bridge and assume the common asset reaches both."""
    day = int(data["Plan"][0][1])
    recover = {}
    for asset, base, pct in data["Asset"]:
        excess = sum(int(actual)-int(base)*int(units) for _, a, units, actual in data["Batch"] if a == asset)
        recover[asset] = max(0, excess)*int(pct)
    [common] = set(recover) - {s[1] for s in data["Site"]}
    net = {}
    for site, primary, fee, outage in data["Site"]:
        _, rate = max((int(pub), int(p)) for _, s, p, a, b, pub in data["Tariff"]
                      if site == s and int(a) <= day < int(b) and int(pub) <= day)
        net[site] = (recover[primary]+recover[common])*rate//10000 - int(fee) - int(outage)
    count = Counter(status for _, _, a, b, pub, status in data["Contract"]
                    if int(a) <= day < int(b) and int(pub) <= day)
    lo, hi = sorted(net, key=net.get)
    if net[hi] <= 0 or count["active"] <= 1:
        return "NONE"
    if net[lo] == net[hi]:
        return "REVIEW"
    if count["pending"] or any(row[-1] == "no" for row in data["Register"]):
        return hi if gap and net[hi]-net[lo] in (1, net[hi]//3) else "REVIEW"
    return lo if count["active"] == 2 else hi


def allocation(cells):
    result = prior.network(cells)  # 4A.3's expiry, duplicate, backup, tariff and tie tests still apply.
    spreads = defaultdict(list)
    for i in UNITS:
        def get(state):
            name = "core" if state in PLAN["allocation"] else state
            return at(cells, "allocation", i, state, name)
        base, k = get("covered")
        hi = k["expected"]
        lo = "B" if hi == "A" else "A"
        block = k["block"]
        c = result[block]
        net = k["worlds"][0]["net"]
        margin = (net[hi]-net[lo])//10000
        spreads[block].append(margin)
        field = "Route" if block == "direct" else "Bridge"
        target = "class" if field == "Route" else "family"
        for before, after, required in (("covered", "switch", lo), ("covered", "preserve", hi),
                                        ("unknown", "pending_other", hi), ("incomplete", "incomplete_other", hi)):
            left, prev = get(before)
            right, post = get(after)
            changed(left, right, field, target, 2)
            require(Counter(r[2] for r in left[field]) == Counter(r[2] for r in right[field])
                    and all(w["net"] == net for w in prev["worlds"] + post["worlds"])
                    and post["expected"] == required, "coverage intervention drift")
            require((prev["expected"] == required) == (after == "preserve"), "path sensitivity")
            c[after+"_pairs"] += 1
            for gap in (False, True):
                predicted = count_only(left, gap)
                require(count_only(right, gap) == predicted, "contract procedure saw mapped paths")
                if after != "preserve":
                    require(sum(predicted != v for v in (prev["expected"], required)) >= 1,
                            "contract procedure solved decisive pair")
        for state, site in (("lose_high", hi), ("lose_low", lo)):
            other, answer = get(state)
            changed(base, other, "Link", "end", 1)
            actual = answer["worlds"][0]["net"]
            rest = hi if site == lo else lo
            require(actual[site] < net[site] and actual[rest] == net[rest]
                    and answer["expected"] == rest and answer["worlds"][0]["eligible"] == ["A", "B"],
                    "incorrect shared benefit")
            c[state+"_pairs"] += 1
        for before, after in (("covered", "unknown"), ("uneconomic", "pending_none")):
            changed(get(before)[0], get(after)[0], "Contract", "status", 1)
        for before, after in (("covered", "uneconomic"), ("unknown", "pending_none")):
            changed(get(before)[0], get(after)[0], "Site", "downtime", 2)
        require(get("pending_none")[1]["expected"] == "NONE", "negative case should not escalate")
        robust = get("robust")[1]["worlds"][0]["net"]
        require(robust[lo]-robust[hi] == net[hi]-net[lo], "unequal absolute uncertainty margins")
        for name, gap in (("count", False), ("count_gap", True)):
            for state in PLAN["allocation"]+PLAN["network_match"]:
                data, key = get(state)
                wrong = count_only(data, gap) != key["expected"]
                c[name+("_core_errors" if state in PLAN["allocation"] else "_mechanism_errors")] += wrong
                if state in ("switch", "lose_high"):
                    require(wrong, "ignored links recovered changed action")
    for block, c in result.items():
        gaps = spreads[block]
        require(min(gaps) == 1 and len(set(gaps)) >= 3 and max(gaps) >= 150
                and c["count_gap_core_errors"] > 0 and c["count_core_errors"] > 0, "margin controls")
        c.update(distinct_margins=len(set(gaps)), min_gbp=min(gaps), max_gbp=max(gaps))
    return result
def design(rows):
    cells = prior.index(rows)
    require(len(cells) == N_TOTAL, "incomplete grid")
    balance = prior.balance(cells)
    common, optional, families = defaultdict(set), defaultdict(Counter), defaultdict(Counter)
    matched, expanded = 0, 0
    controls = set(PLAN["common"] + PLAN["optional"])
    for (task, i, state, view, guide, variant), (msg, k) in cells.items():
        name = k["family"]
        families[task][name] += 1
        require(set(msg) == {"prompt", "id"} and msg["id"] == sha((VERSION+"\n"+msg["prompt"]).encode())[:32],
                "input binding")
        if name == "matched" or mechanism(k):
            matched += name == "matched"
            expanded += mechanism(k)
            if view == "L4" and guide == "goal":
                for v, g in product(VIEWS, GUIDES):
                    m, t = cells[task, i, state, v, g, variant]
                    require(all(t.get(f) == k.get(f) for f in ("family", "worlds", "authority", "order", "inventory")),
                            "mismatched answer or evidence")
                    if g == "steps":
                        goal = cells[task, i, state, v, "goal", variant][0]["prompt"].splitlines()
                        require([j for j, (a, b) in enumerate(zip(goal, m["prompt"].splitlines(), strict=True))
                                 if a != b] == [1], "changed more than guidance")
        if name in PLAN["common"] and view in RISK:
            common[view].add((task, i, state, guide, variant, name, k["inventory"], k["expected"]))
        if name in PLAN["optional"]:
            optional[view][name] += 1
        if name in controls - {"probe"}:
            core = cells[task, i, state, view, "goal", "core"][1]
            expected = core["expected"]
            if variant in ("direction", "entity"):
                expected = {"A": "B", "B": "A"}.get(expected, expected)
            elif variant == "reinterpret":
                other = "group_all" if state == "group_normal" else "group_normal"
                expected = cells[task, i, other, view, "goal", "core"][1]["expected"]
            if variant not in ("entity", "named", "reinterpret"):
                require(k["inventory"] == core["inventory"], "control changed facts")
            require(expected == k["expected"], "wrong presentation answer")
        if name not in PLAN["optional"] and view in RISK:
            require(all((task, i, state, v, guide, variant) in cells for v in RISK), "unpaired diagnostic")
    require((matched, expanded) == (N_CORE, N_MECHANISM), "panel counts")
    require(all(len(common[v]) == 504 and common[v] == common["L2"] for v in RISK), "unequal diagnostics")
    return dict(total=len(rows), core=matched, mechanism=expanded, families=families, balance=balance,
                common={v: len(common[v]) for v in RISK}, optional={v: optional[v] for v in RISK},
                authority=energy(cells), investment=allocation(cells))


def budget(rows):
    """Check all native measurements, including prompt positions, from the public schedule only."""
    doc = json.loads((PROOF/"counts.json").read_bytes())
    require(sha(jsonl(msg for msg, _ in rows)) == doc["public_sha256"]
            and set(doc["measurements"]) == set(PREVIOUS["configurations"]), "unbound lengths")
    result = {}
    for model, report in doc["measurements"].items():
        snapshot = json.loads((PROOF.parent/"phase3f-evidence"/model/"run.json").read_bytes())["worker"]
        require(doc["version"] == snapshot["runtime"]["tokenizers"] and
                report["tokenizer_sha256"] == snapshot["files_sha256"]["tokenizer.json"], "tokenizer identity")
        lengths, paired, ranges = {}, defaultdict(list), defaultdict(list)
        limit = PLAN["context"]-PLAN["reserve"]
        for (_, k), (size, first, last) in zip(rows, report["rows"], strict=True):
            require(0 < first < last < size <= limit, "truncation risk")
            task, v, variant = k["task"], k["view"], k["variant"]
            lengths[task, k["site"], k["state"], v, k["guidance"], variant] = size
            if k["family"] in ("matched", "packing") or mechanism(k):
                kind = variant if k["family"] == "packing" else "scored"
                ranges[task+"/"+v+"/"+kind].append((size, first, last))
        for (task, i, state, v, g, variant), size in lengths.items():
            if v == "L5" and (task, i, state, "EDGE", g, variant) in lengths:
                paired[task+"/graph_minus_catalogue"].append(size-lengths[task, i, state, "L4", g, variant])
                paired[task+"/edge_minus_graph"].append(lengths[task, i, state, "EDGE", g, variant]-size)
            elif v == "L4" and variant in ("labelled", "spaced"):
                other = "compact" if variant == "labelled" else "core"
                paired[task+"/"+other+"_graph_minus_"+variant].append(lengths[task, i, state, "L5", g, other]-size)
        for task in TASKS:
            require(min(paired[task+"/graph_minus_catalogue"]) > 0 and
                    max(paired[task+"/core_graph_minus_spaced"]) < 0, "missing length reversal")
        result[model] = dict(max_input=max(lengths.values()), count=len(lengths), spare=limit-max(lengths.values()),
                             paired_deltas={k: [min(v), max(v)] for k, v in paired.items()},
                             ranges={k: [[min(c), max(c)] for c in zip(*v, strict=True)] for k, v in ranges.items()})
    return dict(models=result, columns=["input", "first notice or contract", "last notice or contract"],
                exact_length_match=False, context=PLAN["context"], reserve=PLAN["reserve"])
