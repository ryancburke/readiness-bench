"""Replay archived counts measured from local tokenizer JSON. No model runtime."""

import json
from collections import defaultdict
from pathlib import Path

from ..experiment.pilot import sha
from ..phase4a.budget import span
from .diagnostics import require
from .generate import PLAN, ROOT, VIEWS
from .panel import PROOF, load, PUBLIC


def report(root: Path, receipt: Path = PROOF/"receipts.json", *, pins=ROOT, extras=()):
    panel, links = load(root, pins=pins)
    raw = receipt.read_bytes()
    require(sha(raw) == (pins/"receipts.sha256").read_text().strip(), "unverified token receipt")
    stored = json.loads(raw)
    require(sha((root/PUBLIC).read_bytes()) == stored["public_sha256"], "wrong input schedule")
    require(set(stored["measurements"]) == {"4b", "14b", "gemma"}, "missing tokenizer")
    limit = PLAN["context"]-PLAN["reserve"]
    results = {}
    for model, record in stored["measurements"].items():
        views, deltas, tasks = (defaultdict(list) for _ in range(3))
        lengths, base, guided = {}, {}, {}
        for (msg, key), row in zip(panel, record["rows"], strict=True):
            n, start, notice, last = row
            ordered = 0 < notice < last < start < n if key["variant"] == "position" else 0 < start < notice < last < n
            require(ordered and n <= limit, "bad record positions or budget")
            lengths[msg["id"]] = n
            tasks[key["task"]].append(n)
            if extras and key["task"] == "action" and key["variant"] not in PLAN["controls"]:
                guided[key["site"], key["state"], key["guidance"], key["view"], key["variant"]] = n
            if key["task"] == "action" and key["variant"] == "base":
                views[key["view"]].append(row)
                base[key["site"], key["state"], key["guidance"], key["view"]] = n
        for (site, state, guidance, view), n in base.items():
            if guidance == "steps":
                deltas["guidance"].append(n-base[site, state, "goal", view])
            if view != "L0":
                previous = VIEWS[VIEWS.index(view)-1]
                deltas[view+"-"+previous].append(n-base[site, state, guidance, previous])
        for (site, state, guidance, view, variant), n in guided.items():
            if variant != "base" and guidance == "steps":
                deltas["additional_guidance"].append(n-guided[site, state, "goal", view, variant])
        for pair in links:
            if pair["task"] == "action":
                deltas[pair["kind"]].append(lengths[pair["second"]]-lengths[pair["first"]])
            elif extras:
                deltas["probe_pairs"].append(lengths[pair["second"]]-lengths[pair["first"]])
        required = (*extras, "additional_guidance", "probe_pairs") if extras else ()
        for name in ("guidance", *PLAN["controls"], "parent", "expiry", "transfer", "reinterpret",
                     "cause", "same_conflict", "local_conflict", *required):
            require(deltas[name] and not any(deltas[name]), f"unmatched token lengths for {name}")
        fields = ("input_tokens", "first_run", "first_notice", "last_notice")
        results[model] = dict(
            count=len(lengths), max_input=max(lengths.values()), margin=limit-max(lengths.values()),
            by_task={task: span(values) for task, values in tasks.items()},
            base={view: {f: span(col) for f, col in zip(fields, zip(*group), strict=True)}
                  for view, group in views.items()},
            paired_deltas={name: dict(n=len(vals), equal=vals.count(0), **span(vals))
                           for name, vals in deltas.items()})
    return dict(models=results, context=PLAN["context"], reserve=PLAN["reserve"],
                tokenizer_version=stored["version"], zero_based_token_positions=True)
