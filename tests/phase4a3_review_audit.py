"""Post hoc review of the frozen Phase 4A.3 development schedule. No model or network access."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
import json
from pathlib import Path

from readiness_bench.artifacts import json_bytes, jsonl
from readiness_bench.phase4a3 import PROOF, VIEWS, paths, portfolio, require, scoring, sha
from readiness_bench.phase4a3.evidence import SCHEMA, parse, render
from readiness_bench.phase4a3.panel import resolve
from tests.phase4a3_independent import energy, live, portfolio as value_portfolio, read


def plant_substitute(t, question):
    """Discard the local rule. When a plant notice is active borrow the unrelated group's rule."""
    t = deepcopy(t)
    day = int(t["Report"][0]["day"])
    [owner] = [h["group"] for h in t["Membership"] if live(day, h)]
    notices = t["Notice"]
    for row in notices:
        if row["scope"] == "P1" and live(day, row):
            del row["rule"]
            [row["rule"]] = [n["rule"] for n in notices
                             if n["scope"] not in (owner, "P1") and live(day, n)]
    return energy(t, question)


def minority_basis(t, question):
    """Ignore certification and dates entirely. Select whichever basis appears only once."""
    t = deepcopy(t)
    counts = Counter(v["basis"] for v in t["Revision"])
    [basis] = [b for b, n in counts.items() if n == 1]
    t["Revision"] = [dict(basis=basis, start="1", end="100", published="1", status="certified")]
    return energy(t, question)[0]


def contract_count(t, use_gap):
    """Drop all route, bridge and installation edges. Compute both net values from public amounts."""
    day = int(t["Plan"][0]["day"])
    assets = {}
    for a in t["Asset"]:
        residual = sum(int(b["actual"]) - int(a["baseRate"]) * int(b["mixUnits"])
                       for b in t["Batch"] if b["asset"] == a["id"])
        assets[a["id"]] = max(0, residual) * Fraction(int(a["recoveryPct"]), 100)
    [common] = set(assets) - {s["primary"] for s in t["Site"]}
    net = {}
    for row in t["Site"]:
        site = row["id"]
        prices = [p for p in t["Tariff"] if p["site"] == site and live(day, p)]
        price = int(max(prices, key=lambda p: int(p["published"]))["pence"])
        net[site] = ((assets[common] + assets[row["primary"]]) * price / 100
                     - int(row["inspection"]) - int(row["downtime"]))
    low, high = sorted(net, key=net.get)
    count = Counter(c["status"] for c in t["Contract"] if live(day, c))
    if net[high] <= 0 or count["active"] <= 1:
        return "NONE"
    if net[high] == net[low]:
        return "REVIEW"
    if count["pending"] or any(r["complete"] == "no" for r in t["Register"]):
        # Deliberately generator-specific. It exploits the published construction of robust cases.
        if use_gap and net[high] - net[low] in (1, net[high] // 3):
            return high
        return "REVIEW"
    return low if count["active"] == 2 else high


def public_predictions(messages):
    """One public input at a time. No answer lookup, previous replies, or fitted parameters."""
    result = {}
    for message in messages:
        t, q = read(message["prompt"])
        if "Run" in t:
            y, worlds, auth = plant_substitute(t, q)
            guesses = dict(borrow=y, minority=minority_basis(t, q))
            detail = (worlds, auth)
        elif q.startswith("Is site"):
            guesses, detail = {}, None  # intentionally action-only
        else:
            guesses = dict(count=contract_count(t, False), count_gap=contract_count(t, True))
            detail = None
        result[message["id"]] = guesses, detail
    return result


def controlled_edits(rows):
    counts = Counter()
    for message, k in rows:
        if (k["task"] != "anchor" or k["family"] != "matched" or k["guidance"] != "goal"
                or not k["state"].startswith("plant")):
            continue
        data, view, style, note = parse(message["prompt"])
        day = int(data["Report"][0][2])
        rows_out = []
        for i, scope, start, end, rule in data["Notice"]:
            if scope == "P1" and int(start) <= day < int(end):
                [rule] = [name for name, _ in data["Rule"] if name != rule]
            rows_out.append((i, scope, start, end, rule))
        trial = render(dict(data, Notice=tuple(rows_out)), view, style, note)
        require(sum(x != y for x, y in zip(message["prompt"].split(), trial.split(), strict=True)) == 1,
                "expected one changed scalar")
        target = resolve(trial)[3]
        direct = energy(*read(trial))
        require(direct == (target["expected"], target["worlds"], target["authority"]), "solver mismatch")
        action, _, authority = plant_substitute(*read(trial))
        counts["plant_presentations"] += 1
        if view == "L4":
            counts["plant_states"] += 1
            counts["wrong_authority"] += authority != target["authority"]
            counts["wrong_action"] += action != target["expected"]
    for unit in portfolio.portfolios():
        for _, _, edited, original, answer, _ in paths.edit(unit):
            for view in VIEWS:
                record, _ = read(render(edited, view, portfolio.display(unit)))
                result = contract_count(record, True)
                require(result == original["expected"], "observed a hidden link")
                counts["mapping_presentations"] += 1
                if view == "L4":
                    counts["mapping_states"] += 1
                    counts["mapping_errors"] += result != answer["expected"]
    return counts


def pair_inventory(rows, pairs, guesses):
    by_id = {k["id"]: (m, k) for m, k in rows}
    pairs_out = []
    for n, (left, right) in enumerate(pairs, 1):
        m, k = by_id[left]
        z, t = by_id[right]
        a, _, _, _ = parse(m["prompt"])
        b, _, _, _ = parse(z["prompt"])
        require(a.keys() == b.keys(), "different tables")
        fields = [r[0]+"."+f for table in a for r, s in zip(a[table], b[table], strict=True)
                  for f, x, y in zip(SCHEMA[table], r, s, strict=True) if x != y]
        require((k["task"], k["site"]) == (t["task"], t["site"]), "crossed pair")
        procedures = {name: [value, guesses[right][0][name]]
                      for name, value in guesses[left][0].items()}
        pairs_out.append(dict(pair=n, unit=f"{k['task']} {k['site']}", labels=[k["expected"], t["expected"]],
                              changed_record_fields=fields, views=[k["view"], t["view"]], predictions=procedures))
    texts = {by_id[i][0]["prompt"] for pair in pairs for i in pair}
    return dict(unique_texts=len(texts), units=Counter(r["unit"] for r in pairs_out), pairs=pairs_out)


def disentangle(messages, pairs):
    """Intervene on one factor at a time in the two least isolated illustrations."""
    by_id = {m["id"]: m["prompt"] for m in messages}

    def checked(data, style, reader):
        labels = set()
        for view in VIEWS:
            text = render(data, view, style)
            answer, worlds, auth = reader(*read(text))
            parsed = resolve(text)[3]
            require((answer, worlds, auth) == (parsed["expected"], parsed["worlds"], parsed.get("authority")),
                    "isolated control disagreement")
            labels.add(answer)
        [answer] = labels
        return answer

    plant, _, display, _ = parse(by_id[pairs[1][1]])
    day = int(plant["Report"][0][2])
    inactive = tuple((n, s, a, str(day) if s == "P1" and int(a) <= day < int(b) else b, r)
                     for n, s, a, b, r in plant["Notice"])
    result = {"2": {"expired": checked(dict(plant, Notice=inactive), display, energy),
                    "active": checked(plant, display, energy)}}
    require(result["2"] == {"expired": "B", "active": "A"}, "plant control")

    left, right = [parse(by_id[i])[0] for i in pairs[19]]
    style = parse(by_id[pairs[19][0]])[2]
    require({k for k in left if left[k] != right[k]} == {"Site", "Contract"}, "unexpected pair 20")
    result["20"] = {}
    for fees, sites in (("high_cost", left), ("ordinary_cost", right)):
        result["20"][fees] = {state: checked(dict(sites, Contract=coverage["Contract"]), style, value_portfolio)
                              for state, coverage in (("active", left), ("pending", right))}
    require(result["20"] == {"high_cost": {"active": "NONE", "pending": "NONE"},
                             "ordinary_cost": {"active": "B", "pending": "REVIEW"}}, "cost/coverage control")
    return result


def risk_probe(rows):
    perfect = scoring.score(rows, jsonl(scoring.simulate(rows)))
    base = scoring.risk(perfect, perfect)
    gates = {view: sum(k["view"] == view and k["guidance"] == "goal" and k["family"] in scoring.CRITICAL
                       for _, k in rows) for view in ("L2", "L4", "L5")}
    # Identical handling of a single malfunction, differing only in presentation.
    faulty = []
    for view in ("L2", "L4"):
        log = list(scoring.simulate(rows))
        i = next(i for i, (_, k) in enumerate(rows) if k["family"] == "presentation" and k["view"] == view)
        log[i]["response"] = "invalid"
        changed = scoring.score(rows, jsonl(log))
        faulty.append(dict(view=view, candidate=scoring.risk(changed, perfect)["status"],
                           reference=scoring.risk(perfect, changed)["status"]))
    return dict(checks=base["family"], screens=base["counts"], diagnostics=gates,
                illustration_at_one_per_thousand_independent={k:round(1-.999**v, 6) for k,v in gates.items()},
                smallest_zero_event_limits=base["minimum_if_zero"], isolated_faults=faulty)


def review(folder):
    pins = json.loads((PROOF/"manifest.json").read_bytes())["files"]

    def load(name):
        raw = (folder/name).read_bytes()
        require(sha(raw) == pins[name], "file drift")
        return raw

    messages = list(map(json.loads, load("prompts.jsonl").splitlines()))
    guesses = public_predictions(messages)
    keys = list(map(json.loads, load("private/key.jsonl").splitlines()))
    pairs = json.loads(load("private/pairs.json"))
    rows = list(zip(messages, keys, strict=True))
    summary = defaultdict(lambda: defaultdict(Counter))
    for m, k in rows:
        require(m["id"] == k["id"], "crossed schedule")
        predictions, detail = guesses[m["id"]]
        if detail is not None:
            require(detail == (k["worlds"], k["authority"]), "plant procedure did not reproduce details")
        for technique, value in predictions.items():
            for slice_name in ("total", k["family"], k["family"]+"/"+k["variant"]):
                c = summary[technique][slice_name]
                c["n"] += 1
                c["hits"] += value == k["expected"]
    return dict(label="Post hoc development checks only. Zero model calls.", procedures=summary,
                interventions=controlled_edits(rows), risk=risk_probe(rows), examples=pair_inventory(rows, pairs, guesses),
                isolated=disentangle(messages, pairs))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    if not __debug__:
        raise ValueError("assertions required")
    print(json_bytes(review(parser.parse_args().folder), pretty=True).decode(), end="")
