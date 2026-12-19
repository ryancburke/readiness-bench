"""Separate full structural checks from the historical eight-state baseline."""

from collections import Counter, defaultdict

from ..artifacts import jsonl
from ..experiment.pilot import sha
from ..phase4a1 import budget, scoring, surface
from ..phase4a1.diagnostics import require
from ..responses import parse
from ..scoring import CORRECT
from .cases import LINKS
from .config import BLOCKS, PLAN, PROOF, ROOT, STOP, block_for, decode

EXTRA = tuple(name for name, _, _ in LINKS)


def tokens(root, receipt=PROOF/"receipts.json"):
    result = budget.report(root, receipt, pins=ROOT, extras=EXTRA)
    require((result["context"], result["reserve"]) == (PLAN["context"], PLAN["reserve"]),
            "token contract mismatch")
    return result


def features(f):
    transitions = Counter(a.start for a in f.assignments if a.start > 1)
    return dict(meters=len(f.meters), report_day=f.report, rows=len(f.assignments),
                shared_dates=sum(n > 1 for n in transitions.values()),
                first_usage=sum(r.meter == f.assignments[0].meter for r in f.runs),
                n_early=sum(r.day < 10 for r in f.runs),
                on_transition=sum(r.day in transitions for r in f.runs),
                initial_periods=sum(a.start == 1 and a.end == 21 for a in f.assignments))


def screen(panel):
    return {b: surface.screen(((m, k) for m, k in panel if block_for(k["site"]) == b),
                              decoder=decode, additional=features, size=STOP["factories_per_generator"])
            for b in BLOCKS}


def score(panel, links, data: bytes, *, structural=EXTRA):
    included = frozenset(structural) | {"transfer"}
    keys = {k["id"]: k for _, k in panel}
    responses = parse(data, keys)
    rows, results = defaultdict(list), {}
    for ident, record in responses.records.items():
        rows[block_for(keys[ident]["site"])].append(record)
    for block in BLOCKS:
        subset = [k for k in keys.values() if block_for(k["site"]) == block]
        comparisons = [c for c in links if block_for(c["site"]) == block]
        base = scoring.summary(subset, comparisons, jsonl(rows[block]), detail=True)
        for field in ("responses_sha256", "provenance_label"):
            del base[field]  # The unmodified input is fingerprinted once, before partitioning.
        base["eight_state_baseline_only"] = base.pop("factory_checks")
        joint = defaultdict(set)
        for c in comparisons:
            if c["task"] == "action" and c["kind"] in included:
                joint[c["site"], c["view"], c["guidance"]].update((c["first"], c["second"]))
        checks = defaultdict(Counter)
        for (_, view, guidance), ids in joint.items():
            outcomes = [scoring.outcome(keys[i], responses.records.get(i))[0] for i in ids]
            row = checks[f"{view}.{guidance}"]
            row["factories"] += 1
            row["all_structural_actions_correct"] += all(value in CORRECT for value in outcomes)
            for error in ("wrong_choice", "unsupported_choice", "unnecessary_abstention", "invalid", "missing", "failed"):
                row["any_"+error] += error in outcomes
        require(len(checks) == len(PLAN["views"])*2 and all(
            c["factories"] == STOP["factories_per_generator"] for c in checks.values()), "missing structural cases")
        results[block] = dict(base, structural_factories=checks)
    return dict(purpose="offline diagnostic scoring, with structural cases required",
                provenance_label=responses.source, responses_sha256=sha(data),
                scheduled=len(keys), received=len(responses.records), blocks=results)
