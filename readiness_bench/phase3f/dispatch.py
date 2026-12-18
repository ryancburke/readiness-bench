"""Public-only one-shot runner using the original workers and append-only ledger."""

import json
import platform
import time
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..comparison.dispatch import request
from ..comparison.runtime import worker as qwen
from ..phase3e.runtime import worker as gemma
from ..experiment.execution import Reply, _initialize, _ledger, _record, _records, _validate_reply
from ..experiment.pilot import sha
from ..local.process import Process
from ..local.schedule import design
from ..local.trial import _check_input, _check_result, _within_limits
from .design import BUDGET, MODELS, TIME_LIMIT_S, VERSION
from .panel import ROOT, pin, public

LOCAL, MOCK = f"LOCAL/{VERSION}", f"MOCK/{VERSION}"


def worker(model: str, assets: Path, weights: Path | None):
    if model not in MODELS or (weights is None) != (model == "4b"):
        raise ValueError("use --weights only for Gemma or Qwen 14B")
    return gemma(assets, weights) if model == "gemma" else qwen(model, assets, weights)


def settings(model: str, calls: list[dict]) -> dict:
    spec = design()
    if model not in MODELS or len(calls) != BUDGET:
        raise ValueError("unexpected configuration")
    return dict(block=model, sampling="greedy", budget=BUDGET, retries=0, schedule_sha256=sha(json_bytes(calls)),
                seed=spec["seed"], context_limit=spec["context_limit"], time_limit_s=TIME_LIMIT_S,
                request_timeout_s=spec["request_timeout_s"], memory_budget_gib=spec["memory_budget_gib"])


def validate(model, calls, manifest):
    if (manifest["source"] not in (LOCAL, MOCK) or
            any(manifest[k] != v for k, v in settings(model, calls).items())):
        raise ValueError("wrong schedule or settings")
    if manifest["source"] == LOCAL:
        for field in ("worker", "inputs"):
            if sha(json_bytes(manifest[field])) != pin()[field][model]:
                raise ValueError(f"{field} drift")
    spec = design()
    for c, info in zip(calls, manifest["inputs"], strict=True):
        _check_input(info, c["prompt"], spec)


def preflight(calls, model, engine, identity):
    """Verify every context before any reservation or generation."""
    manifest = settings(model, calls) | dict(
        source=LOCAL if type(engine) is Process else MOCK, worker=identity,
        driver_python=platform.python_version(), platform=platform.platform(),
        code_sha256={p.name: sha(p.read_bytes()) for p in ROOT.glob("*.py")},
        inputs=[request(engine, model, c, "encode", 30) for c in calls])
    validate(model, calls, manifest)
    return manifest


def run(root: Path, model: str, directory: Path, engine, identity: dict, budget: int):
    if model not in MODELS or budget != BUDGET or directory.exists():
        raise ValueError("requires exact budget and a new ledger")
    calls = public(root)
    manifest = preflight(calls, model, engine, identity)
    data, spec = json_bytes(manifest, pretty=True), design()
    _initialize(directory, data)
    start = time.monotonic()
    with _ledger(directory, data, write=True) as db:
        for i, c in enumerate(calls):
            left = TIME_LIMIT_S - (time.monotonic() - start)
            if left <= 0:
                raise TimeoutError("block time exhausted")
            with db:
                db.execute("INSERT INTO attempts VALUES (?, ?)", (i, c["call"]))
            issued = time.monotonic()
            try:
                result = request(engine, model, c, "generate", min(left, spec["request_timeout_s"]))
                _check_result(result, manifest["inputs"][i], spec)
            except Exception as exc:
                _record(db, c["call"], Reply(failure=type(exc).__name__,
                                            latency_ms=round(1000 * (time.monotonic() - issued), 3)))
                raise
            seconds = time.monotonic() - issued
            _record(db, c["call"], Reply(response=result, input_tokens=result["input"]["input_tokens"],
                                         output_tokens=result["output_tokens"], latency_ms=round(1000 * seconds, 3)))
            _within_limits(result, spec, seconds)
            if time.monotonic() - start > TIME_LIMIT_S:
                raise TimeoutError("block time exhausted")
            if (i + 1) % 48 == 0:
                print(f"{model} recorded {i+1}/{BUDGET}", flush=True)
    write_new(directory / "timing.json", json_bytes({"elapsed_s": round(time.monotonic() - start, 3)}))


def replay(root: Path, model: str, directory: Path):
    calls = public(root)
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    validate(model, calls, manifest)
    with _ledger(directory, data, write=False) as db:
        rows = _records(db, calls, BUDGET)
    timing = directory / "timing.json"
    return manifest, rows, json.loads(timing.read_bytes()) if timing.exists() else {"elapsed_s": None}


def check(root, model, manifest, rows):
    calls = public(root)
    validate(model, calls, manifest)
    spec = design()
    for c, r, info in zip(calls, rows, manifest["inputs"], strict=True):
        if r["retry_history"] or any(r[k] != v for k, v in c.items() if k != "prompt"):
            raise ValueError("pairing or retry mismatch")
        raw, state = r["raw"], r["state"]
        if raw is not None:
            _validate_reply(Reply(**raw))
            if raw["latency_ms"] is None:
                raise ValueError("missing request timing")
        if state == "completed":
            _check_result(raw["response"], info, spec)
            if (raw["failure"] is not None or raw["input_tokens"] != info["input_tokens"]
                    or raw["output_tokens"] != raw["response"]["output_tokens"]):
                raise ValueError("wrong token counts")
        elif state in ("interrupted", "missing"):
            if raw is not None:
                raise ValueError("unexpected output")
        elif state != "failed" or not raw["failure"] or raw["response"] is not None:
            raise ValueError("invalid attempt state")
