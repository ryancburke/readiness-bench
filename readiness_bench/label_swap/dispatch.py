"""Twelve durable reservations using the frozen local worker. No answer key."""

import json
import platform
import time
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..calibration.panel import TIME_LIMIT_S, WORKER_SHA
from ..experiment.execution import Reply, _initialize, _ledger, _record, _records
from ..experiment.pilot import sha
from ..local.process import Process
from ..local.schedule import design
from ..local.trial import Engine, _check_input, _check_result, _within_limits
from .panel import BUDGET, CAP, INPUT_SHA, SCHEDULE_SHA, VERSION, schedule

LOCAL = f"LOCAL/{VERSION}"
MOCK = f"MOCK/{VERSION}"


def validate(manifest: dict, calls: list[dict]) -> None:
    spec = design()
    if (manifest["source"] not in (LOCAL, MOCK) or manifest["schedule_sha256"] != SCHEDULE_SHA
            or manifest["cap"] != CAP or spec["output_limit"] != CAP):
        raise ValueError("unexpected label-swap protocol")
    if manifest["source"] == LOCAL and (
            sha(json_bytes(manifest["worker"])) != WORKER_SHA
            or sha(json_bytes(manifest["inputs"])) != INPUT_SHA):
        raise ValueError("worker or tokenization drift")
    for call, tokens in zip(calls, manifest["inputs"], strict=True):
        _check_input(tokens, call["prompt"], spec)


def run(directory: Path, engine: Engine, identity: dict) -> None:
    if directory.exists():
        raise FileExistsError("run already exists, use score for replay")
    calls, spec = schedule(), design()
    manifest = {
        "source": LOCAL if type(engine) is Process else MOCK,
        "worker": identity, "schedule_sha256": SCHEDULE_SHA, "cap": CAP,
        "driver_python": platform.python_version(), "platform": platform.platform(),
        "code_sha256": {p.name: sha(p.read_bytes()) for p in Path(__file__).parent.glob("*.py")},
        "seed": spec["seed"], "request_timeout_s": spec["request_timeout_s"],
        "context_limit": spec["context_limit"], "memory_budget_gib": spec["memory_budget_gib"],
        "time_limit_s": TIME_LIMIT_S, "budget": BUDGET, "retries": 0,
        "inputs": [engine.tokenize(c["prompt"]) for c in calls],
    }
    validate(manifest, calls)
    data = json_bytes(manifest, pretty=True)
    _initialize(directory, data)
    start = time.monotonic()
    with _ledger(directory, data, write=True) as db:
        for i, call in enumerate(calls):
            remaining = TIME_LIMIT_S - (time.monotonic() - start)
            if remaining <= 0:
                raise TimeoutError("label-swap time exhausted")
            with db:
                db.execute("INSERT INTO attempts VALUES (?, ?)", (i, call["call"]))
            issued = time.monotonic()
            try:
                result = engine.generate(call["prompt"], min(spec["request_timeout_s"], remaining))
                elapsed = time.monotonic() - issued
                _check_result(result, manifest["inputs"][i], spec)
            except Exception as exc:
                _record(db, call["call"], Reply(failure=type(exc).__name__,
                                               latency_ms=round(1000 * (time.monotonic() - issued), 3)))
                raise
            _record(db, call["call"], Reply(response=result, input_tokens=result["input"]["input_tokens"],
                                           output_tokens=result["output_tokens"], latency_ms=round(elapsed * 1000, 3)))
            _within_limits(result, spec, elapsed)
            if time.monotonic() - start > TIME_LIMIT_S:
                raise TimeoutError("label-swap time exhausted")
    write_new(directory / "timing.json", json_bytes({"elapsed_s": round(time.monotonic() - start, 3)}))


def replay(directory: Path) -> tuple[dict, list[dict], dict]:
    calls = schedule()
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    validate(manifest, calls)
    with _ledger(directory, data, write=False) as db:
        rows = _records(db, calls, BUDGET)
    timing = directory / "timing.json"
    return manifest, rows, json.loads(timing.read_bytes()) if timing.exists() else {"elapsed_s": None}
