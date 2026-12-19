"""A separate ledger for each configuration. No answer file is opened here."""

import json
import platform
import time
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..experiment.execution import Reply, _initialize, _ledger, _record, _records
from ..experiment.pilot import sha
from ..local.process import Process
from ..local.schedule import design
from ..local.trial import _check_input, _check_result, _within_limits
from .panel import BLOCKS, VERSION, public
from .runtime import MODULE, validate_identity

LOCAL, MOCK = f"LOCAL/{VERSION}", f"MOCK/{VERSION}"


def request(engine, block, call, op, timeout):
    message = [op, call["prompt"]]
    if block != "4b":
        message.append(call["cap"])
    return engine.request(message, timeout)


def validate(block: str, manifest: dict, calls: list[dict]) -> None:
    if (manifest["source"] not in (LOCAL, MOCK) or manifest["block"] != block
            or manifest["schedule_sha256"] != sha(json_bytes(calls))
            or manifest["budget"] != BLOCKS[block] or manifest["retries"] != 0):
        raise ValueError("unexpected configuration or schedule")
    if manifest["source"] == LOCAL:
        validate_identity(block, manifest["worker"])
        if sha(json_bytes(manifest["inputs"])) != json.loads((MODULE / "tokenization.json").read_bytes())[block]:
            raise ValueError("chat tokenization differs from frozen inputs")
    spec = design()
    for c, tokens in zip(calls, manifest["inputs"], strict=True):
        _check_input(tokens, c["prompt"], spec | {"output_limit": c["cap"]})


def preflight(root, block, engine, identity):
    calls = public(root, block)
    spec = design()
    manifest = dict(source=LOCAL if type(engine) is Process else MOCK, block=block, worker=identity,
                    schedule_sha256=sha(json_bytes(calls)), budget=BLOCKS[block], retries=0,
                    seed=spec["seed"], context_limit=spec["context_limit"], time_limit_s=spec["time_limit_s"],
                    request_timeout_s=spec["request_timeout_s"], memory_budget_gib=spec["memory_budget_gib"],
                    driver_python=platform.python_version(), platform=platform.platform(),
                    code_sha256={p.name: sha(p.read_bytes()) for p in MODULE.glob("*.py")},
                    inputs=[request(engine, block, c, "encode", 30) for c in calls])
    validate(block, manifest, calls)
    return manifest


def run(root, block, directory, engine, identity):
    if directory.exists():
        raise FileExistsError("existing ledger, use replay")
    calls = public(root, block)
    manifest = preflight(root, block, engine, identity)
    data = json_bytes(manifest, pretty=True)
    spec = design()
    _initialize(directory, data)
    start = time.monotonic()
    with _ledger(directory, data, write=True) as db:
        for i, call in enumerate(calls):
            remaining = spec["time_limit_s"] - (time.monotonic() - start)
            if remaining <= 0:
                raise TimeoutError("block time exhausted")
            with db:
                db.execute("INSERT INTO attempts VALUES (?, ?)", (i, call["call"]))
            issued = time.monotonic()
            try:
                result = request(engine, block, call, "generate", min(spec["request_timeout_s"], remaining))
                elapsed = time.monotonic() - issued
                _check_result(result, manifest["inputs"][i], spec | {"output_limit": call["cap"]})
            except Exception as exc:
                _record(db, call["call"], Reply(failure=type(exc).__name__,
                                               latency_ms=round(1000 * (time.monotonic() - issued), 3)))
                raise
            _record(db, call["call"], Reply(response=result, input_tokens=result["input"]["input_tokens"],
                                           output_tokens=result["output_tokens"], latency_ms=round(1000*elapsed, 3)))
            _within_limits(result, spec, elapsed)
            if time.monotonic() - start > spec["time_limit_s"]:
                raise TimeoutError("block time exhausted")
            if (i + 1) % 24 == 0:
                print(f"{block} recorded {i+1}/{len(calls)}", flush=True)
    write_new(directory / "timing.json", json_bytes({"elapsed_s": round(time.monotonic() - start, 3)}))


def check_rows(block, calls, manifest, rows):
    validate(block, manifest, calls)
    spec = design()
    for call, row, info in zip(calls, rows, manifest["inputs"], strict=True):
        if (row["retry_history"] or any(row[k] != v for k, v in call.items() if k != "prompt")):
            raise ValueError("wrong pairing, order or retry")
        raw, state = row["raw"], row["state"]
        if state == "completed":
            _check_result(raw["response"], info, spec | {"output_limit": call["cap"]})
            if (raw["failure"] is not None or raw["input_tokens"] != info["input_tokens"]
                    or raw["output_tokens"] != raw["response"]["output_tokens"]):
                raise ValueError("inconsistent receipt")
        elif state in ("interrupted", "missing"):
            if raw is not None:
                raise ValueError("unexpected response")
        elif state != "failed" or not raw["failure"]:
            raise ValueError("unknown attempt state")


def replay(root: Path, block: str, directory: Path):
    calls = public(root, block)
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    with _ledger(directory, data, write=False) as db:
        rows = _records(db, calls, len(calls))
    check_rows(block, calls, manifest, rows)
    timing = directory / "timing.json"
    return manifest, rows, json.loads(timing.read_bytes()) if timing.exists() else {"elapsed_s": None}
