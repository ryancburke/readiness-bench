"""Replay the disclosed shortcut against the locked texts. No learned predictions."""

from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import sys

from tests.phase4a3_independent import read
from tests.phase4c1_review_audit import (energy_action, energy_rule, energy_totals, legacy_inverse,
                                         money, shortcut)
from readiness_bench.phase4c1.sample import draw
from readiness_bench.phase4c1a import PLAN, TASKS, VIEWS, WORDS, require, sha
from readiness_bench.phase4c1a.contrasts import PAIRS, edits, gate, index
from readiness_bench.phase4c1a.panel import PRIVATE, PUBLIC, original


def predict(text):
    """Run each procedure on a single public input, with no case identifier or answer."""
    data, _ = read(text)
    result = {"archived": shortcut(text)}
    if "Run" in data:
        basis = legacy_inverse(data)
        totals = energy_totals(data, basis)
        result["always_all"] = energy_action(totals, "GROUP_ALL")
        result["defer"] = ("INSUFFICIENT" if energy_rule(data) in ("MISSING", "GROUP_CONFLICT")
                           else result["archived"])
        guess = "gross" if any(8*int(r["recovered"]) > 3*int(r["gross"]) for r in data["Run"]) else "net"
        result["recovery"] = energy_action(energy_totals(data, guess), energy_rule(data))
        day = int(data["Report"][0]["day"])
        parent, = (m["group"] for m in data["Membership"] if int(m["start"]) <= day < int(m["end"]))
        rules = {n["rule"] for n in data["Notice"] if n["scope"] == parent and int(n["start"]) <= day < int(n["end"])}
        if len(rules) == 1:
            includes, = (r["includes"] for r in data["Rule"] if r["id"] in rules)
            result["parent"] = energy_action(totals, "GROUP_ALL" if includes == "both" else "GROUP_NORMAL")
    else:
        amounts = money(data)
        result["ranking"] = "A" if amounts["A"] >= amounts["B"] else "B"
        result["no_paths"] = shortcut(text, False)
        result["incomplete_flag"] = ("REVIEW" if any(r["complete"] == "no" for r in data["Register"])
                                     else result["ranking"])
        # If both still hold the asset use numerical ranking. On removal pick the remaining holder.
        common, = {r["id"] for r in data["Asset"]} - {r["primary"] for r in data["Site"]}
        day = int(data["Plan"][0]["day"])
        holders = {r["site"] for r in data["Link"] if r["asset"] == common and int(r["start"]) <= day < int(r["end"])}
        result["holder"] = next(iter(holders)) if len(holders) == 1 else result["ranking"]
    return result


ATTACKS = {"certification": ["archived", "recovery"], "authority": ["archived", "parent"],
           "missing": ["always_all", "defer"], "conflict": ["always_all", "defer"],
           "identity": ["archived"], "installation": ["archived", "holder"],
           "tariff": ["archived"], "pending": ["archived", "no_paths"],
           "incomplete": ["incomplete_flag"], "value": ["ranking"]}


def review(folder):
    base = original()
    raw, private = [(folder / path).read_bytes() for path in (PUBLIC, PRIVATE)]
    messages = list(map(json.loads, raw.splitlines()))
    # The archived reader assumes A before B in the prepared-value task. Its domain here is records only.
    predictions = {p["id"]: predict(p["prompt"]) for p in messages + [m for m, k in base]
                   if "\nRecords Table\n" in p["prompt"]}
    supplement = list(zip(messages, map(json.loads, private.splitlines()), strict=True))
    cells = index(base, supplement)
    counts, by_state = defaultdict(Counter), defaultdict(Counter)
    for p, k in base + supplement:
        if k["kind"] == "verified":
            continue
        f = "original" if "family" not in k else k["family"]
        hit = predictions[p["id"]]["archived"] == k["expected"]
        for c in [counts[f], by_state["/".join([f, k["task"], k["state"], k["kind"]])]]:
            c["total"] += 1
            c["correct"] += hit
    require(counts["original"] == dict(total=768, correct=768), "original shortcut no longer reproduces")
    blocks, detail = defaultdict(lambda: defaultdict(set)), defaultdict(Counter)
    matrices = []
    for task in TASKS:
        for i in draw()["selected"][task]:
            for edge in PAIRS[task]:
                checks = []
                for v, w in product(VIEWS, WORDS):
                    (a, left), (b, right) = [cells[task, i, s, v, w] for s in (edge.left, edge.right)]
                    require(a.split("\nRecords Table\n")[0] == b.split("\nRecords Table\n")[0]
                            and a.splitlines()[-1] == b.splitlines()[-1], "uncontrolled prompt change")
                    block = left["block"]
                    edits(edge, read(a)[0], read(b)[0], block)
                    decisive = left["expected"] != right["expected"]
                    misses = {}
                    for attack in ATTACKS[edge.mechanism]:
                        misses[attack] = any(predictions[k["id"]][attack] != k["expected"] for k in (left, right))
                    checks.append((decisive, misses))
                require(all(x == checks[0] for x in checks), "presentation-dependent shortcut")
                group = block + "/" + edge.mechanism
                bucket = blocks[group]
                bucket["units"].add(i)
                bucket["decisive" if decisive else "stable"].add(i)
                name = block + "/" + edge.name
                c = detail[name]
                c["pairs"] += 1
                c["changed"] += int(decisive)
                for attack, miss in misses.items():
                    c[attack+"_joint_misses"] += int(miss)
                    c[attack+"_decisive_misses"] += int(decisive and miss)
                    if not decisive and miss:
                        bucket[attack + "_stable_misses"].add(i)
                    if decisive and miss:
                        bucket[attack + "_misses"].add(i)
                        if attack == ATTACKS[edge.mechanism][0]:
                            bucket["joint_misses"].add(i)
                matrices.append(dict(task=task, block=block, unit=i, pair=edge.name,
                                     left=left["expected"], right=right["expected"], misses=misses))
    summary = {}
    for name, bucket in blocks.items():
        attacks = ATTACKS[name.split("/")[1]]
        fields = ["units", "decisive", "stable", "joint_misses"] + [a+"_misses" for a in attacks]
        fields.extend(a+"_stable_misses" for a in attacks)
        summary[name] = {field: len(bucket[field]) for field in fields}
    decision = gate(summary)
    decision["primary_problems"] = list(decision["problems"])
    for name, row in summary.items():
        for attack in ATTACKS[name.split("/")[1]][1:]:
            # Blanket deferral is tested on the stable cases where it actually makes a mistake.
            metric = "defer_stable_misses" if attack == "defer" else attack+"_misses"
            if not row[metric]:
                decision["problems"].append(name + "/" + attack)
    if decision["problems"]:
        decision["construction"] = "hold"
    return dict(source="synthetic structural tests only", public_sha256=sha(raw), key_sha256=sha(private),
                model_calls=0, archived=counts, by_state=by_state, blocks=summary, by_pair=detail,
                pairs=len(matrices), pair_presentations=4*len(matrices), attacks=ATTACKS, decision=decision)


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])), indent=2, sort_keys=True))
