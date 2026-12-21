"""Exercise collection and scoring without any learned responses or native runtime."""

from collections import Counter
import json

from ..artifacts import json_bytes
from ..phase4c1.analysis import Mock
from . import MODELS, TOTAL, require, sha
from .analysis import score
from .freeze import PRIVATE, PUBLIC, SLOTS
from .ledger import FAULTS, events, replay

REPORT = "mock/analysis.json"
TAPE = "mock/journal.jsonl"


def run(files):
    public, schedule = files[PUBLIC], files[SLOTS]
    summary = {}
    for fault in FAULTS:
        raw = b"".join(json_bytes(e) for e in events(public, schedule, fault))
        status, replies = replay(raw, public, schedule, fault)
        summary[fault] = status
        if fault == "complete":
            require(replies is not None, "completion failed")
            files[TAPE] = raw
            closed = replies
        else:
            require(status["reserved"] == 3 and replies is None
                    and status["stop"] == ("incomplete" if fault == "interrupt" else fault),
                    "failed to withhold incomplete run")
    keys = list(map(json.loads, files[PRIVATE].splitlines()))
    report = score(keys, closed)
    files[REPORT] = json_bytes(report)

    # These separate evaluator-only fixtures never enter the collector.
    perfect = score(keys, {(m,k["id"]): Mock(k["expected"]) for m in MODELS for k in keys})
    require(all(x["grade"] == "correct" for x in perfect["outcomes"].values())
            and all(x["all_four"] and x["interaction"] == 0 for x in perfect["orders"])
            and all(x["both"] for x in perfect["pairs"]["supplement"])
            and all(x["implied_correct"] == (True if len(x["ids"]) == 2 else None)
                    for x in perfect["components"]), "perfect fixtures")
    faults = [Mock("?"), Mock(state="failed"), Mock(state="interrupted"), Mock(state="missing")]
    mixed = score(keys, {(m,k["id"]): faults[(j+i)%4] for j,m in enumerate(MODELS) for i,k in enumerate(keys)})
    results = Counter(x["grade"] for x in mixed["outcomes"].values())
    require(results == {s: TOTAL//4 for s in ("invalid","failed","interrupted","missing")}
            and all(row["unavailable"] and not row["both"] for row in mixed["transitions"]),
            "unavailable outcomes lost")
    return dict(source="MOCK_ONLY", human_responses=0, model_calls=0, generation_budget=0,
                closed_report_sha256=sha(files[REPORT]), journals=summary,
                evaluator_only=dict(perfect=TOTAL, unavailable=results),
                paired_changes=Counter(r["axis"] for r in report["transitions"]),
                components=len(report["components"]), order_factorials=len(report["orders"]),
                original_pairs=len(report["pairs"]["original_pairs"]),
                evidence_pairs=len(report["pairs"]["supplement"]),
                empty_cells=sum(r["rate"] is None for r in report["pairs"]["by_block"].values()))
