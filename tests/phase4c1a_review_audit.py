"""Post-design counterexamples and planning arithmetic. No model or dispatch path.

The readers know the generator structure. Their inputs are single public texts.
All comparisons with private answers happen afterwards. Never change a frozen gate.
"""

from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import sys

from readiness_bench.artifacts import jsonl
from readiness_bench.phase4c1 import PROOF as ORIGINAL
from readiness_bench.phase4c1.analysis import draws, unit_order
from readiness_bench.phase4c1a import BASE, MODELS, PROOF, REPO, VIEWS, WORDS, require, sha
from readiness_bench.phase4c1a.__main__ import assess
from readiness_bench.phase4c1a.contrasts import PAIRS, index
from readiness_bench.phase4c1a.panel import PRIVATE, PUBLIC, original
from tests.phase4a3_independent import energy, live, portfolio, read
from tests.phase4c1_review_audit import energy_totals
from tests.phase4c1a_challenges import predict


def reduced(text: str, *, omit: bool):
    """Keep the other operations exact. Replace one relation in memory only."""
    data, question = read(text)
    if "Run" in data:
        day = int(data["Report"][0]["day"])
        first, second, third, *_ = sorted(data["Revision"], key=lambda r: int(r["start"]))
        require(int(first["start"]) < int(second["start"]) < int(third["start"]), "ambiguous ranks")
        # Ignore all statuses and expiry dates. Optionally skip publication as well.
        use = second if omit or int(second["published"]) <= day else first
        data["Revision"] = [dict(basis=use["basis"], status="certified", start=day, published=day, end=day+1)]
        answer, worlds, auth = energy(data, question)
        if question.startswith("Which policy governs,"):
            answer = auth + " " + use["basis"]
        if question.startswith("What are the certified"):
            answer = " ".join(map(str, energy_totals(data, use["basis"])))
    else:
        day = int(data["Plan"][0]["day"])
        extra, = {a["id"] for a in data["Asset"]} - {s["primary"] for s in data["Site"]}
        # Never inspect Link.asset. Either assume both or count active rows per site.
        counts = {} if omit else Counter(r["site"] for r in data["Link"] if live(day, r))
        data["Link"] = []
        for s in data["Site"]:
            assets = [s["primary"]]
            if omit or counts[s["id"]] >= 2:
                assets.append(extra)
            data["Link"].extend(dict(site=s["id"], asset=a, start=day, end=day+1) for a in assets)
        answer, worlds, _ = portfolio(data, question)
        if question.startswith("Is the primary asset"):
            labels = {frozenset({True}): "YES", frozenset({False}): "NO", frozenset({True, False}): "UNKNOWN"}
            answer = " ".join(labels[frozenset(s in w["eligible"] for w in worlds)] for s in "AB")
        if question.startswith("What is the net benefit"):
            net = worlds[0]["net"]
            require(all(n % 10000 == 0 for n in net.values()), "fractional pound")
            answer = " ".join(str(net[s] // 10000) for s in "AB")
    return answer, worlds


def states(task: str, mechanism: str) -> set[str]:
    return {s for e in PAIRS[task] if e.mechanism == mechanism for s in (e.left, e.right)}


FOCUS = {"anchor": states("anchor", "certification"), "allocation": states("allocation", "installation")}


def omissions(schedule):
    """Check all records presentations, then count each business state only once."""
    records, unique, components = Counter(), defaultdict(Counter), defaultdict(Counter)
    for msg, key in schedule:
        if "\nRecords Table\n" not in msg["prompt"]:
            require(key["kind"] == "verified", "missing records")
            continue
        target = key["expected"], key["worlds"]
        require(reduced(msg["prompt"], omit=False) == target, "simplified rule no longer exact")
        records[key.get("family", "original_" + key["kind"])] += 1
        answer, worlds = reduced(msg["prompt"], omit=True)
        task, state = key["task"], key["state"]
        if key["kind"] in ("authority", "amounts") and key.get("family"):
            if state in FOCUS[task]:
                components[task + "/" + key["kind"]].update(total=1, correct=int(answer == target[0]))
        elif key.get("family", "direct") == "direct" and (
                key["kind"], key["view"], key["wording"]) == ("direct", "L2", "original"):
            names = [task]
            if state in FOCUS[task]:
                names.append(task + "/focused_states")
            for name in names:
                unique[name].update(total=1, action=int(answer == target[0]), worlds=int(worlds == target[1]))
    require(records.total() == 3312, "lost record prompts")
    return dict(exact_with_rank_date_or_counts=records, exact_total=records.total(),
                without_date_or_links=unique, without_date_or_links_component_probes=components)


def installation(cells):
    edges = [e for e in PAIRS["allocation"] if e.mechanism == "installation"]
    pairs, complete = defaultdict(Counter), Counter()
    for i in unit_order("allocation"):
        cases = {s: cells["allocation", i, s, "L2", "original"] for s in FOCUS["allocation"]}
        net = {}
        for state, (_, key) in cases.items():
            world, = key["worlds"]
            require(set(world["eligible"]) == {"A", "B"}, "eligibility changed")
            net[state] = world["net"]
        require(net["lead_loss"] == net["covered"], "compensation no longer exact")
        for edge in edges:
            before, after = net[edge.left], net[edge.right]
            lost, = [s for s in "AB" if before[s] != after[s]]
            other, = set("AB") - {lost}
            margin, loss = before[lost] - before[other], before[lost] - after[lost]
            require(min(before.values()) > 0 and loss > 0 and loss != margin, "outside two-site proof")
            a, b = [cases[s][1]["expected"] for s in (edge.left, edge.right)]
            require((a != b) == (0 < margin < loss) and (a == b or b == other), "switch mismatch")
            pairs[edge.name].update(pairs=1, switches=int(a != b))
        for attack in ("archived", "holder"):
            hits = {s: predict(text)[attack] == k["expected"] for s, (text, k) in cases.items()}
            for edge in edges:
                pairs[edge.name][attack + "_both"] += int(hits[edge.left] and hits[edge.right])
            complete[attack] += int(all(hits.values()))
    return dict(pairs=pairs, all_three_pairs_correct_by_unit=complete, units=len(unit_order("allocation")))


def certification(cells):
    switches, coverage = [], {}
    units = unit_order("anchor")
    for block, rule in product(BASE["blocks"]["anchor"], ("all", "normal")):
        counts = Counter(late_switch=0, sham_switch=0, no_publication_both_correct=0)
        for i in units:
            cases = [cells["anchor", i, s+"_"+rule, "L2", "original"] for s in ("group", "late", "sham")]
            group, late, sham = [k for _, k in cases]
            if group["block"] != block:
                continue
            a, b, c = [k["expected"] for k in (group, late, sham)]
            x, y, z = [k["worlds"][0] for k in (group, late, sham)]
            require(x == z and x["basis"] != y["basis"] and
                    any(x[f] != y[f] for f in ("a_kwh", "b_kwh")), "unexpected revision effect")
            counts.update(units=1, late_switch=int(a != b), sham_switch=int(a != c))
            left, right, placebo = [reduced(text, omit=True)[0] == k["expected"] for text, k in cases]
            counts["no_publication_both_correct"] += int(left and right) + int(left and placebo)
            if a != b:
                switches.append(dict(block=block, rule=rule, site=i, before=a, after=b))
        coverage[block + "/" + rule] = counts
    samples = [{units[j] for j in indices} for indices in draws("anchor")]
    support = {s["site"] for s in switches}
    absent = {str(i): sum(i not in sample for sample in samples) for i in sorted(support)}
    return dict(by_block=coverage, switches=switches, resamples=len(samples), missing_site=absent,
                missing_all=sum(sample.isdisjoint(support) for sample in samples))


def historical_rate(model: str):
    """Observed input volume per second of logged request latency, never a forecast."""
    examples = {"4b": "phase3b-evidence/4b", "14b": "phase3b-evidence/14b",
                "gemma": "phase3e-evidence/panel", "9b": "phase4c0-evidence/9b"}
    path = REPO / "docs" / examples[model]
    run = json.loads((path / "run.json").read_bytes())
    require(run["worker"]["revision"] == BASE["models"][model]["revision"], "wrong historical model")
    rows = [json.loads(line)["raw"] for line in (path / "responses.jsonl").read_bytes().splitlines()]
    require(len(rows) == run["budget"] and all(r["latency_ms"] > 0 for r in rows), "incomplete history")
    rate = 1000 * sum(r["input_tokens"] for r in rows) / sum(r["latency_ms"] for r in rows)
    return dict(source=examples[model], calls=len(rows), max_input=max(r["input_tokens"] for r in rows),
                max_output=max(r["output_tokens"] for r in rows), input_per_request_second=round(rate, 2))


def budgets(base, extra):
    """Price complete families, without producing a dispatch list or changing either archive."""
    time_limit = BASE["proposed"]["block_s"]
    volumes = defaultdict(Counter)
    for folder, schedule in ((ORIGINAL, base), (PROOF, extra)):
        digest = sha(jsonl(m for m, _ in schedule))
        for model in MODELS:
            receipt = json.loads((folder / f"tokens-{model}.json").read_bytes())
            require(receipt["public_sha256"] == digest and receipt["model"] == model, "receipt mismatch")
            for (_, k), (size, _, _) in zip(schedule, receipt["rows"], strict=True):
                bucket = "original" if folder == ORIGINAL else "other"
                if folder == PROOF:
                    if k["family"].endswith("_order"):
                        bucket = "order"
                    elif k["state"] in FOCUS[k["task"]]:
                        bucket = "certification" if k["task"] == "anchor" else "installation"
                volumes[bucket]["calls"] += 1
                volumes[bucket][model] += size
    require(volumes["original"]["calls"] == len(MODELS)*len(base), "lost original calls")
    scopes = {"original": ["original"], "focused_proposal": ["original", "order", "certification", "installation"],
              "both": list(volumes)}
    totals = {}
    for name, buckets in scopes.items():
        counts = sum((volumes[b] for b in buckets), Counter())
        calls = counts.pop("calls")
        n = calls // len(MODELS)
        totals[name] = dict(calls=calls, per_model=n, input_tokens=sum(counts.values()), tokens_by_model=counts,
                            seconds_per_slot=round(time_limit/n, 3),
                            required_input_per_wall_second={m: round(counts[m]/time_limit, 2) for m in MODELS})
    energy = [k for _, k in extra if (k["kind"], k["task"]) == ("amounts", "anchor")]
    long = [k for k in energy if len(k["expected"]) >= 32]
    return dict(seconds_per_model=time_limit, calls_by_group={g: c["calls"] for g, c in volumes.items()},
                scopes=totals, historical_examples={m: historical_rate(m) for m in MODELS},
                supplement_energy_amounts=dict(total=len(energy), max_chars=max(len(k["expected"]) for k in energy),
                                               length_32_or_more=Counter(k["state"] for k in long),
                                               sites=sorted({k["site"] for k in long})))


def review(folder: Path):
    require(__debug__, "run without optimisation")
    decision = assess(folder)
    base = original()
    extra = list(zip(*(map(json.loads, (folder/p).read_bytes().splitlines())
                       for p in (PUBLIC, PRIVATE)), strict=True))
    cells = index(base, extra)
    # One count per state is sufficient only if presentation did not change truth.
    for (t, i, s, _, _), (_, k) in cells.items():
        anchor = cells[t, i, s, VIEWS[0], WORDS[0]][1]
        require((k["expected"], k["worlds"]) == (anchor["expected"], anchor["worlds"]), "truth drift")
    budget = budgets(base, extra)
    require(budget["scopes"]["both"]["calls"] == decision["planned_if_both_approved"], "slot count drift")
    return dict(source="post-design synthetic checks and archived token counts", model_calls=0,
                manifest=decision["manifest_sha256"], locked_control_checks=decision["control_checks"],
                installation=installation(cells), certification=certification(cells),
                restricted_readers=omissions(base + extra), planning=budget)


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])), indent=2, sort_keys=True))
