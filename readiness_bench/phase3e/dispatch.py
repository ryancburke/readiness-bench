"""Public-only one-shot runner using Gemma and append-only ledger."""

import json
import platform
import time
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..comparison.dispatch import request
from ..comparison.panel import BLOCKS as PRIOR, public as controls
from ..experiment.execution import Reply, _initialize, _ledger, _record, _records
from ..experiment.pilot import sha
from ..local.process import Process
from ..local.schedule import design
from ..local.trial import _check_input, _check_result, _within_limits
from ..phase3d.design import BUDGET
from ..phase3d.panel import public as benchmark
from .runtime import MODULE, pins, validate_identity

BLOCKS = {"interface": PRIOR["interface"], "panel": BUDGET}
TIME_LIMIT = {"interface": 1800, "panel": 5400}
VERSION = pins()["version"]

LOCAL, MOCK = f"LOCAL/{VERSION}", f"MOCK/{VERSION}"


def public(root: Path, block: str) -> list[dict]:
    if block == "interface":
        return controls(root, block)
    if block == "panel":
        return benchmark(root)
    raise ValueError("unknown block")


def settings(block: str, calls: list[dict]) -> dict:
    spec = design()
    if block not in BLOCKS or len(calls) != BLOCKS[block]:
        raise ValueError("unexpected configuration")
    return dict(block=block, budget=BLOCKS[block], retries=0, schedule_sha256=sha(json_bytes(calls)),
                sampling="greedy", seed=spec["seed"], context_limit=spec["context_limit"], time_limit_s=TIME_LIMIT[block],
                request_timeout_s=spec["request_timeout_s"], memory_budget_gib=spec["memory_budget_gib"])


def validate(block, calls, manifest):
    if (manifest["source"] not in (LOCAL, MOCK) or
            any(manifest[k] != v for k, v in settings(block, calls).items())):
        raise ValueError("wrong schedule or settings")
    if manifest["source"] == LOCAL:
        validate_identity(manifest["worker"])
        if sha(json_bytes(manifest["inputs"])) != pins()["inputs"][block]:
            raise ValueError("native chat or tokenization drift")
    spec = design()
    for c, info in zip(calls, manifest["inputs"], strict=True):
        _check_input(info, c["prompt"], spec | {"output_limit": c["cap"]})


def run(root: Path, block: str, directory: Path, engine, identity: dict, budget: int):
    if budget != BLOCKS[block] or directory.exists():
        raise ValueError("requires exact budget and a new ledger")
    calls = public(root, block)
    manifest = settings(block, calls) | dict(
        source=LOCAL if type(engine) is Process else MOCK, worker=identity,
        driver_python=platform.python_version(), platform=platform.platform(),
        code_sha256={p.name: sha(p.read_bytes()) for p in MODULE.glob("*.py")},
        inputs=[request(engine, block, c, "encode", 30) for c in calls])
    validate(block, calls, manifest)
    data, spec = json_bytes(manifest, pretty=True), design()
    _initialize(directory, data)
    start = time.monotonic()
    with _ledger(directory, data, write=True) as db:
        for i, c in enumerate(calls):
            left = TIME_LIMIT[block] - (time.monotonic() - start)
            if left <= 0:
                raise TimeoutError("block time exhausted")
            with db:
                db.execute("INSERT INTO attempts VALUES (?, ?)", (i, c["call"]))
            issued = time.monotonic()
            try:
                result = request(engine, block, c, "generate", min(left, spec["request_timeout_s"]))
                _check_result(result, manifest["inputs"][i], spec | {"output_limit": c["cap"]})
            except Exception as exc:
                _record(db, c["call"], Reply(failure=type(exc).__name__,
                                            latency_ms=round(1000 * (time.monotonic() - issued), 3)))
                raise
            seconds = time.monotonic() - issued
            _record(db, c["call"], Reply(response=result, input_tokens=result["input"]["input_tokens"],
                                         output_tokens=result["output_tokens"], latency_ms=round(1000 * seconds, 3)))
            _within_limits(result, spec, seconds)
            if time.monotonic() - start > TIME_LIMIT[block]:
                raise TimeoutError("block time exhausted")
            if (i + 1) % 24 == 0:
                print(f"{block} recorded {i+1}/{budget}", flush=True)
    write_new(directory / "timing.json", json_bytes({"elapsed_s": round(time.monotonic() - start, 3)}))


def replay(root: Path, block: str, directory: Path):
    calls = public(root, block)
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    validate(block, calls, manifest)
    with _ledger(directory, data, write=False) as db:
        rows = _records(db, calls, BLOCKS[block])
    timing = directory / "timing.json"
    return manifest, rows, json.loads(timing.read_bytes()) if timing.exists() else {"elapsed_s": None}


def check(root, block, manifest, rows):
    calls = public(root, block)
    validate(block, calls, manifest)
    spec = design()
    for c, r, info in zip(calls, rows, manifest["inputs"], strict=True):
        if r["retry_history"] or any(r[k] != v for k, v in c.items() if k != "prompt"):
            raise ValueError("pairing or retry mismatch")
        raw, state = r["raw"], r["state"]
        if state == "completed":
            _check_result(raw["response"], info, spec | {"output_limit": c["cap"]})
            if (raw["failure"] is not None or raw["input_tokens"] != info["input_tokens"]
                    or raw["output_tokens"] != raw["response"]["output_tokens"]):
                raise ValueError("wrong token counts")
        elif state in ("interrupted", "missing"):
            if raw is not None:
                raise ValueError("unexpected output")
        elif state != "failed" or not raw["failure"] or raw["response"] is not None:
            raise ValueError("invalid attempt state")
