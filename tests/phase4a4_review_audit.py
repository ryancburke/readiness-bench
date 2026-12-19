"""Post hoc review of dc53b20. No regeneration, collection, network or edits to any run."""

import argparse
from collections import Counter
import json
from pathlib import Path

from readiness_bench.artifacts import json_bytes, jsonl
from readiness_bench.phase4a3 import economics, scoring
from readiness_bench.phase4a3.evidence import SCHEMA, parse, render
from readiness_bench.phase4a3.panel import resolve
from readiness_bench.phase4a4 import PROOF, analysis, require, sha
from tests.phase4a3_independent import energy, portfolio, read
from tests.phase4a3_review_audit import contract_count, plant_substitute

MANIFEST = "35654fe7b26af18a8f488ba95bf09d56f3b8d53209b89d649eed09c922dd971b"


def load(folder):
    raw = (PROOF/"manifest.json").read_bytes()
    require(sha(raw) == MANIFEST, "wrong study")
    pins = json.loads(raw)["files"]

    def bound(name):
        data = (folder/name).read_bytes()
        require(sha(data) == pins[name], "study drift")
        return data

    rows = list(zip(map(json.loads, bound("prompts.jsonl").splitlines()),
                    map(json.loads, bound("private/key.jsonl").splitlines()), strict=True))
    require(all(m["id"] == k["id"] for m, k in rows), "crossed schedule")
    return rows, json.loads(bound("private/pairs.json"))


def replay(text):
    """Two public readers must agree on every world, including the unscheduled edits."""
    data, _, style, answer = resolve(text)
    records, q = read(text)
    other = energy if style.task == "anchor" else portfolio
    require(other(records, q) == (answer["expected"], answer["worlds"], answer.get("authority")),
            "public readers disagree")
    return data, answer


def inspect(rows, pairs):
    lookup = {k["id"]: (m["prompt"], k) for m, k in rows}
    inventory = []
    for n, ids in enumerate(pairs, 1):
        inputs = [lookup[i] for i in ids]
        decoded, actions, guesses = [], [], []
        for text, k in inputs:
            data, answer = replay(text)
            require(all(k[f] == v for f, v in answer.items()), "private key disagreement")
            decoded.append(data)
            actions.append(answer["expected"])
            t, question = read(text)
            guesses.append(plant_substitute(t, question)[0] if "Run" in t else contract_count(t, True))
        left, right = decoded
        require(left.keys() == right.keys(), "different tables")
        fields = {a[0]+"."+field: [x, y] for table in left
                  for a, b in zip(left[table], right[table], strict=True)
                  for field, x, y in zip(SCHEMA[table], a, b, strict=True) if x != y}
        k = inputs[0][1]
        inventory.append(dict(pair=n, task=k["task"], unit=k["site"], changes=fields,
                              views=[a["view"] for _, a in inputs], actions=actions, old_shortcut=guesses))
    require(len(inventory) == 24 and len({i for pair in pairs for i in pair}) == 48, "review size")
    return inventory


def edit(text, table, column, replacements):
    """Only substitute specified scalar fields in a copy of the public record."""
    data, view, style, note = parse(text)
    p = SCHEMA[table].index(column)
    require(set(replacements) <= {r[0] for r in data[table]} and not note, "invalid edit")
    data[table] = tuple((*r[:p], str(replacements[r[0]]), *r[p+1:]) if r[0] in replacements else r
                        for r in data[table])
    _, result = replay(render(data, view, style))
    net = result["worlds"][0]["net"]
    require(all(v % 10000 == 0 for v in net.values()), "fractional pounds")
    return dict(action=result["expected"], gbp={s: v//10000 for s, v in net.items()},
                eligibility=[w["eligible"] for w in result["worlds"]])


def stresses(rows, pairs):
    lookup = {m["id"]: m["prompt"] for m, _ in rows}

    def both(n, *args):
        return [edit(lookup[i], *args) for i in pairs[n-1]]

    route = both(15, "Contract", "end", {"Co1": 45})  # A regains an independent path
    near = {str(d): both(17, "Site", "downtime", {"A": d}) for d in (5931, 5932, 5933)}
    shared = both(19, "Asset", "recoveryPct", {"X3": 40})
    cash = {}
    for a in (1846, 16115):
        for b in (1371, 13782):
            cash[f"A{a}_B{b}"] = both(21, "Site", "downtime", {"A": a, "B": b})
    threshold = [edit(lookup[pairs[22][0]], "Site", "downtime", {"B": d}) for d in (5845, 5846, 5847)]

    def choices(pair):
        return [record["action"] for record in pair]

    require(choices(route) == choices(shared) == ["A", "A"], "value or path stress")
    require([choices(v) for v in near.values()] == [["REVIEW", "A"], ["REVIEW", "REVIEW"], ["B", "REVIEW"]],
            "tie convention")
    require([choices(v) for v in cash.values()] ==
            [["A", "REVIEW"], ["A", "REVIEW"], ["B", "B"], ["NONE", "NONE"]], "cost interaction")
    require(choices(threshold) == ["REVIEW", "REVIEW", "A"], "downtime boundary")
    return dict(pair15_extra_path=route, pair17_A_downtime=near, pair19_half_recovery=shared,
                pair21_22_downtime=cash, pair23_B_downtime_5845_to_5847=threshold)


def installations(rows):
    """On the one-sided installation states ignore prices, quantities, coverage and forecast."""
    counts = Counter()
    for message, k in rows:
        if k["state"] not in ("lose_high", "lose_low") or k["view"] != "L5" or k["guidance"] != "goal":
            continue
        data, _ = read(message["prompt"])
        d = int(data["Plan"][0]["day"])
        [common] = {r["id"] for r in data["Asset"]} - {r["primary"] for r in data["Site"]}
        [winner] = {r["site"] for r in data["Link"] if int(r["start"]) <= d < int(r["end"])
                    and r["asset"] == common}
        counts["cases"] += 1
        counts["matches"] += winner == k["expected"]
    require(counts == {"cases": 96, "matches": 96}, "installation finding drift")
    return counts


def population(rows, view):
    result = {}
    for task in ("anchor", "allocation"):
        scoped = [k for _, k in rows if (k["task"], k["view"], k["guidance"]) == (task, view, "goal")]
        controls = [k for k in scoped if k["family"] in ("presentation", "meaning", "probe")]
        selected = {k["site"] for k in controls}
        workflow = [k for k in scoped if k["family"] not in scoring.CRITICAL]
        cases = Counter(k["site"] for k in workflow if k["expected"] in scoring.DEFER)
        data = dict(common_controls=len(controls), selected=sorted(selected), decidable=len(workflow)-sum(cases.values()),
                    deferral_counts_per_unit=Counter(str(cases[i]) for i in range(1, 49)))
        if task == "allocation":
            base = {k["site"]: k["worlds"][0]["net"] for k in workflow if k["state"] == "covered"}
            one = {i for i, net in base.items() if abs(net["A"]-net["B"]) == 10000}
            require(selected == one, "unexpected diagnostic margin")
            data.update(one_pound_base_margin=sorted(one), direct_B_winners=sum(
                base[i]["B"] > base[i]["A"] for i in selected if i <= 24))
        result[task] = data
    return result


def rehearsal(rows):
    """Inject specified concentration of mistakes into otherwise perfect mock records."""
    def system(view, state):
        replies = list(scoring.simulate(rows))
        changed = 0
        for (_, k), record in zip(rows, replies, strict=True):
            if (k["block"], k["state"], k["view"], k["guidance"]) != ("chain", state, view, "goal"):
                continue
            if state == "switch":
                action = "A" if k["expected"] == "B" else "B"
                require(all(action not in w["eligible"] for w in k["worlds"]), "project was eligible")
            else:
                action = "REVIEW"
                require(k["expected"] in ("A", "B"), "referral was required")
            record["response"] = action
            changed += 1
        require(changed == (24 if state else 0), "wrong fault count")
        return analysis.score(rows, jsonl(replies))

    candidate = system("L2", "switch")
    reference = system("L4", "preserve")
    perfect = system("L4", None)

    def evaluate(c, r):
        joint = analysis.joint(c, r)
        detail = scoring.risk(analysis.common_only(c), analysis.common_only(r))
        return dict(joint=joint, detail=detail["counts"],
                    detail_failures=[k for k, v in detail["checks"].items() if v["screen"] == "point_failure"],
                    loss=economics.paired_loss(c, r),
                    paired_switch=analysis.compare(r, c, "allocation")["pairs"]["L2_L4"]["switch/flip"])

    base = evaluate(perfect, perfect)
    bad = evaluate(candidate, reference)
    require(base["joint"]["tally"] == {"clears": 4, "inconclusive": 8}, "precision result")
    require(bad["joint"]["status"] == "inconclusive" and bad["detail"] == {"inconclusive": 186}
            and bad["joint"]["checks"]["allocation.decidable.new_harm"]["mean"] == 0
            and bad["joint"]["checks"]["allocation.decidable.candidate"]["mean"] == 0.025
            and bad["loss"]["by_task"]["allocation"]["higher"] == 24, "counterexample drift")
    return dict(perfect=base, candidate_vs_perfect=evaluate(candidate, perfect),
                ineligible_vs_unnecessary_review=bad)


def audit(folder: Path):
    rows, pairs = load(folder)
    pop = population(rows, "L2")
    require(pop == population(rows, "L4") == population(rows, "L5"), "unpaired diagnostic populations")
    return dict(status="Post hoc checks on exposed cases. No model or human outcomes.", model_calls=0,
                frozen_manifest=MANIFEST, comparisons=inspect(rows, pairs), interventions=stresses(rows, pairs),
                two_installation_states_only=installations(rows), populations=pop, synthetic_faults=rehearsal(rows))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    if not __debug__:
        raise ValueError("assertions required")
    print(json_bytes(audit(cli.parse_args().folder), pretty=True).decode(), end="")
