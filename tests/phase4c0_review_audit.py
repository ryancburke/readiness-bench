"""Retrospective checks on exposed records only. No model or new experimental cases."""

import argparse
import json
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3f import archive as earlier, panel as components
from readiness_bench.phase4a4 import PROOF, require, sha
from readiness_bench.phase4c0 import archive, panel
from tests.phase4a4_review_audit import load
from tests.phase4b1_independent import parse, schedule
from tests.test_phase3f_evidence import read

DOCS = Path(__file__).resolve().parents[1] / "docs"


def recordings(root, version, comparison_sha, module):
    """Anchor portable records in the original comparison, then run its scorer."""
    folder = DOCS / f"{version}-evidence"
    raw = (folder / "comparison.json").read_bytes()
    require(sha(raw) == comparison_sha, "comparison changed")
    for model, fingerprint in json.loads(raw)["digests"].items():
        require(digest(folder / model) == fingerprint, "recording changed")
        _, rows = module.audit(root, model, folder / model)
        require(all(r["state"] == "completed" for r in rows), "incomplete archive")
        yield model, [r["raw"]["response"]["text"].strip(" \r\n\t") for r in rows]


def direction_audit(root):
    panel.verify_panel(root, create=True)
    prompts, tables = schedule(root / panel.PUBLIC)
    # A deterministic control using string order, without a decimal parser.
    lexical = 0
    for p in prompts:
        (_, _, d, _), target = parse(p)
        values = dict(row.split() for row in p["prompt"].splitlines()[-3:-1])
        choose = max if d == "higher" else min
        lexical += int(choose(values, key=values.get) == target)
    by_model = {}
    pin = "02963f0c76a8fa01899081987ff9916c19d7ec601dff8ef649f6012425da28d5"
    for model, replies in recordings(root, "phase4c0", pin, archive):
        hits = {}
        for message, reply in zip(prompts, replies, strict=True):
            key, target = parse(message)
            require(reply in ("A", "B"), "unexpected action")
            hits[key] = reply == target
        modes = {}
        for mode in ("plain", "generic"):
            both = {d: sum(all(hits[mode, t, d, first] for first in "AB") for t in tables)
                    for d in ("higher", "lower")}
            correct = {d: sum(hits[mode, t, d, first] for t, first in product(tables, "AB"))
                       for d in both}
            modes[mode] = dict(correct_of_16=correct, both_row_orders_of_8=both,
                               complete_of_8=sum(all(hits[mode, t, d, first]
                                                     for d, first in product(both, "AB")) for t in tables))
        by_model[model] = modes
    return dict(observed=by_model, string_comparison_control=dict(correct=lexical, prompts=len(prompts)))


def selection_audit(root):
    """Post hoc counterexample. Apply one common filter and retain the complement."""
    components.verify_panel(root, create=True)
    messages = components.public(root)
    keys = list(map(json.loads, (root / "private/key.jsonl").read_bytes().splitlines()))
    hits = {}
    pin = "8ff114dee0da11882cb25a24a58a307e1640e2963447682bd5aa39fa916e038c"
    for model, replies in recordings(root, "phase3f", pin, earlier):
        hits[model] = {}
        for k, p, reply in zip(keys, messages, replies, strict=True):
            if k["variant"] != "base" or k["rule"] == "UNKNOWN":
                continue
            target, _, _ = read(p["prompt"])
            require(target == k["expected"] and k["call"] == p["call"], "component key mismatch")
            hits[model][k["site"], k["rule"], k["task"]] = reply == target
    cells = list(product(range(1, 49), ("ALL", "NORMAL")))
    tasks = ("single", "route", "totals", "compact", "guided")
    require(all(set(h) == {(*c, t) for c in cells for t in tasks} for h in hits.values()), "cell drift")
    kept = [c for c in cells if all(h[*c, "single"] for h in hits.values())]

    def summary(group):
        counts = Counter(site for site, _ in group)
        models = {}
        for m, h in hits.items():
            correct = {t: sum(h[*c, t] for c in group) for t in tasks}
            # Separate prompts. Their joint success does not reveal the model's internal steps.
            cross = Counter()
            for c in group:
                parts = "both" if h[*c, "single"] and h[*c, "route"] else "one_or_neither"
                outcome = "right" if h[*c, "compact"] else "wrong"
                cross[parts + "_and_combined_" + outcome] += 1
            models[m] = dict(correct=correct, component_vs_combined=cross)
        return dict(cells=len(group), factories=len(counts), both_policies=sum(n == 2 for n in counts.values()),
                    policies=Counter(r for _, r in group), models=models)

    return dict(all_supplied=summary(cells), all_three_correct_on_single=summary(kept),
                complement=summary([c for c in cells if c not in kept]))


def design_audit(folder):
    """Inspect every matched core state, without choosing a pilot subset."""
    rows, _ = load(folder)
    manifest = json.loads((PROOF / "manifest.json").read_bytes())
    raw = (PROOF / "counts.json").read_bytes()
    require(sha(raw) == manifest["evidence"]["counts.json"], "token receipts changed")
    counts = json.loads(raw)
    require(counts["public_sha256"] == manifest["files"]["prompts.jsonl"], "wrong token schedule")
    paired = defaultdict(dict)
    for (p, k), tokens in zip(rows, counts["measurements"]["4b"]["rows"], strict=True):
        if k["family"] == "matched" and k["guidance"] == "goal" and k["view"] in ("L2", "L3", "L4"):
            group = paired[k["task"], k["site"], k["state"]]
            require(k["view"] not in group, "duplicate view")
            group[k["view"]] = k, p["prompt"], tokens[0]
    tasks = {}
    for task in ("anchor", "allocation"):
        deltas = defaultdict(set)
        choices, questions = Counter(), Counter()
        supplied, ranked, units = defaultdict(dict), 0, set()
        for (current, site, state), views in paired.items():
            if current != task:
                continue
            units.add(site)
            k, prompt, _ = views["L2"]
            for other, text, _ in views.values():
                require(all(other[f] == k[f] for f in ("order", "inventory", "expected", "worlds")),
                        "mismatched evidence or reference")
                require(prompt.splitlines()[:3] == text.splitlines()[:3] and
                        prompt.split("\nRecords ")[1].splitlines()[1:] ==
                        text.split("\nRecords ")[1].splitlines()[1:], "changed goal or record body")
            for before, after in (("L2", "L3"), ("L3", "L4"), ("L2", "L4")):
                deltas[after + "_minus_" + before].add(views[after][2] - views[before][2])
            choices[k["expected"]] += 1
            questions[prompt.splitlines()[0]] += 1
            if task == "anchor" and state.startswith(("plant_", "group_")):
                supplied[site][state] = k["expected"]
            if task == "allocation" and len(k["worlds"]) == 1:
                world = k["worlds"][0]
                ranked += int(len(world["eligible"]) == 2 and min(world["net"].values()) > 0)
        require(len(units) == 48 and choices.total() == 48 * (6 if task == "anchor" else 8), "missing states")
        info = dict(units=len(units), states=choices.total(), answers=choices, question_counts=questions,
                    input_token_changes_4b={k: sorted(v) for k, v in deltas.items()})
        if task == "anchor":
            require(all(len(s) == 4 for s in supplied.values()) and len(supplied) == 48, "missing policy")
            info["same_winner_all_four_supplied"] = sum(len(set(s.values())) == 1 for s in supplied.values())
        else:
            info["single_world_two_eligible_positive"] = ranked
        tasks[task] = info
    return tasks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase4a4", type=Path, help="existing verified development package")
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        result = dict(phase4c0=direction_audit(Path(temp) / "screen"),
                      phase3f_retrospective=selection_audit(Path(temp) / "historical"),
                      phase4a4_design_only=design_audit(args.phase4a4))
    print(json.dumps(result, indent=2, sort_keys=True))
