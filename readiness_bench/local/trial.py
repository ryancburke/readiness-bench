"""One-shot execution. Import the frozen ledger utilities without changing the mock driver."""

import json
import platform
import time
from pathlib import Path
from typing import Protocol

from ..artifacts import json_bytes, write_new
from ..experiment.execution import Reply, _initialize, _ledger, _record, _records
from ..experiment.pilot import sha
from .assets import model_spec, runtime_spec
from .process import Process
from .schedule import design, schedule

SOURCE = "LOCAL/phase3a-v1"
SIMULATED = "MOCK/phase3a-v1"
# Digest of all 96 ordered tokenization receipts before any generation.
INPUT_SHA = "b55ad14dd9387daa77abab2ed991ef2fff3c2b9ad8d05fffda0e7b2ca7c0c618"


class Engine(Protocol):
    def tokenize(self, prompt: str) -> dict: ...
    def generate(self, prompt: str, timeout: float) -> dict: ...


def _check_input(data: dict, prompt: str, spec: dict) -> None:
    if data["prompt_sha256"] != sha(prompt.encode()):
        raise ValueError("input text mismatch")
    if type(data["input_tokens"]) is not int or not 0 < data["input_tokens"] <= (
            spec["context_limit"] - spec["output_limit"]):
        raise ValueError("context budget exceeded")
    for field in ("chat_sha256", "tokens_sha256"):
        if len(data[field]) != 64 or len(bytes.fromhex(data[field])) != 32:
            raise ValueError("missing chat or token signature")


def _check_result(answer: dict, tokenization: dict, spec: dict) -> None:
    if answer["input"] != tokenization:
        raise ValueError("input drift between preflight and generation")
    if answer["finish"] not in ("stop", "length") or not isinstance(answer["text"], str):
        raise ValueError("malformed generation receipt")
    if type(answer["output_tokens"]) is not int or not 0 < answer["output_tokens"] <= spec["output_limit"]:
        raise ValueError("output token budget exceeded")
    if answer["finish"] == "length" and answer["output_tokens"] != spec["output_limit"]:
        raise ValueError("inconsistent output limit")
    if type(answer["peak_bytes"]) is not int or answer["peak_bytes"] <= 0:
        raise ValueError("worker memory measurement unavailable")


def _within_limits(result: dict, spec: dict, seconds: float) -> None:
    if result["peak_bytes"] > spec["memory_budget_gib"] * (1 << 30):
        raise RuntimeError("worker memory budget exceeded")
    if seconds > spec["request_timeout_s"]:
        raise TimeoutError("request timeout")


def _inspect(manifest: dict, calls: list[dict]) -> None:
    spec = design()
    if manifest["source"] not in (SOURCE, SIMULATED) or manifest["design"] != spec:
        raise ValueError("different experiment")
    if manifest["source"] == SOURCE:
        env, model = manifest["identity"], model_spec()
        if (env["model"] != model["repo"] or env["revision"] != model["revision"]
                or env["runtime"] != runtime_spec() or env["stop_ids"] != [151643, 151645]
                or not env["network_denied"] or not env["canary_denied"]
                or sha(json_bytes(manifest["inputs"])) != INPUT_SHA):
            raise ValueError("unexpected worker identity or tokenization")
    for item, call in zip(manifest["inputs"], calls, strict=True):
        _check_input(item, call["prompt"], spec)
    _check_input(manifest["probe_input"], spec["preflight_prompt"], spec)


def _probe(directory: Path, engine: Engine, manifest: dict, resume: bool) -> None:
    """An incomplete reservation is never silently replayed, including for the disposable probe."""
    spec = manifest["design"]
    marker = directory / "probe-reserved.json"
    receipt = directory / "probe.json"
    binding = sha(json_bytes(manifest))
    if not resume:
        write_new(marker, json_bytes({"binding": binding}))
        start = time.monotonic()
        result = engine.generate(spec["preflight_prompt"], spec["request_timeout_s"])
        write_new(receipt, json_bytes({"binding": binding, "result": result,
                                       "elapsed_s": time.monotonic() - start}))
    recorded = json.loads(receipt.read_bytes())
    if recorded["binding"] != binding or json.loads(marker.read_bytes()) != {"binding": binding}:
        raise ValueError("preflight binding mismatch")
    _check_result(recorded["result"], manifest["probe_input"], spec)
    _within_limits(recorded["result"], spec, recorded["elapsed_s"])


def execute(pilot: Path, directory: Path, engine: Engine, identity: dict, *, resume: bool = False) -> dict:
    spec, calls = design(), schedule(pilot)
    if directory.exists() and not resume:
        raise FileExistsError("run already exists")
    manifest = {
        "source": SOURCE if type(engine) is Process else SIMULATED,
        "design": spec, "identity": identity,
        "host": {"platform": platform.platform(), "python": platform.python_version()},
        "inputs": [engine.tokenize(c["prompt"]) for c in calls],
        "probe_input": engine.tokenize(spec["preflight_prompt"]),
    }
    _inspect(manifest, calls)
    data = json_bytes(manifest, pretty=True)
    if not resume:
        _initialize(directory, data)
    with _ledger(directory, data, write=True) as db:
        _probe(directory, engine, manifest, resume)
        if not resume:
            write_new(directory / "start.json", json_bytes({"start": time.time()}))
        started = json.loads((directory / "start.json").read_bytes())["start"]
        previous = _records(db, calls, spec["budget"])
        index = sum(row["state"] != "missing" for row in previous)
        if any(row["state"] == "failed" for row in previous):
            raise RuntimeError("previous attempt failed, stop for review")
        for row in previous:
            if row["state"] == "completed":
                _within_limits(row["raw"]["response"], spec, row["raw"]["latency_ms"] / 1000)
        deadline = time.monotonic() + spec["time_limit_s"] - (time.time() - started)
        for i in range(index, spec["budget"]):
            elapsed = time.time() - started
            remaining = min(deadline - time.monotonic(), spec["time_limit_s"] - elapsed)
            if elapsed < 0 or remaining <= 0:
                raise TimeoutError("pilot wall-time budget exceeded")
            timeout = min(spec["request_timeout_s"], remaining)
            call = calls[i]
            with db:
                db.execute("INSERT INTO attempts VALUES (?, ?)", (i, call["call"]))
            start = time.monotonic()
            try:
                result = engine.generate(call["prompt"], timeout)
                duration = time.monotonic() - start
                _check_result(result, manifest["inputs"][i], spec)
            except Exception as exc:
                _record(db, call["call"], Reply(failure=type(exc).__name__,
                                               latency_ms=round(1000 * (time.monotonic() - start), 3)))
                raise
            _record(db, call["call"], Reply(response=result, input_tokens=result["input"]["input_tokens"],
                                           output_tokens=result["output_tokens"],
                                           latency_ms=round(duration * 1000, 3)))
            _within_limits(result, spec, duration)
            if duration > timeout:
                raise TimeoutError("pilot wall-time budget exceeded")
            if (i + 1) % 12 == 0:
                print(f"Recorded {i + 1}/{spec['budget']} scheduled calls.", flush=True)
        if not (directory / "end.json").exists():
            write_new(directory / "end.json", json_bytes({"end": time.time()}))
    return replay(pilot, directory)[0]


def replay(pilot: Path, directory: Path) -> tuple[dict, list[dict]]:
    """Read recorded data without loading a model or reading the key."""
    spec, calls = design(), schedule(pilot)
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    _inspect(manifest, calls)
    with _ledger(directory, data, write=False) as db:
        rows = _records(db, calls, spec["budget"])
    for row, tokens in zip(rows, manifest["inputs"], strict=True):
        if row["state"] == "completed":
            raw = row["raw"]
            _check_result(raw["response"], tokens, spec)
            if (tokens["input_tokens"] != raw["input_tokens"]
                    or raw["response"]["output_tokens"] != raw["output_tokens"]):
                raise ValueError("token count mismatch")
    return {
        "source": manifest["source"], "manifest_sha256": sha(data), "records_sha256": sha(json_bytes(rows)),
        "input_sha256": sha(json_bytes(manifest["inputs"])),
        "model": manifest["identity"], "scheduled": len(rows),
        "attempts": sum(r["state"] != "missing" for r in rows),
        **{s: sum(r["state"] == s for r in rows) for s in ("completed", "failed", "interrupted", "missing")},
    }, rows
