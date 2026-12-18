"""Run one predeclared panel. The isolated Phase 3A worker only sees text."""

import json
import platform
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes, write_new
from ..experiment.execution import Reply, _initialize, _ledger, _record, _records
from ..experiment.pilot import sha
from ..local.assets import MODULE, runtime_spec, verify_model
from ..local.process import Process, profile
from ..local.schedule import design
from ..local.trial import _check_input, _check_result, _within_limits
from .panel import BLOCKS, BUDGET, INPUT_SHA, SCHEDULE_SHA, TIME_LIMIT_S, VERSION, WORKER_SHA, schedule

LOCAL = f"LOCAL/{VERSION}"
MOCK = f"MOCK/{VERSION}"


@contextmanager
def worker(path: Path, cap: int):
    """Reuse the unmodified worker with one fixed generation cap per launch."""
    assets = path.resolve(strict=True)
    identity = verify_model(assets / "model")
    code = (MODULE / "worker.py").read_text()
    identity["code_sha256"] = {p.name: sha(p.read_bytes()) for p in sorted(MODULE.glob("*.py"))}
    canary = assets / "denied-canary"
    if not canary.exists():
        canary.touch(exist_ok=False)
    if canary.is_symlink() or not canary.is_file() or canary.read_bytes():
        raise ValueError("unexpected canary")
    if cap not in BLOCKS:
        raise ValueError("unapproved cap")
    with TemporaryDirectory(dir=assets) as temp:
        env = {"HOME": temp, "TMPDIR": temp, "PATH": "/usr/bin:/bin",
               "HF_HOME": temp, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
               "TRANSFORMERS_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
        command = ["/usr/bin/sandbox-exec", "-p", profile(assets, Path(temp)),
                   str(assets / "venv/bin/python"), "-I", "-B", "-u", "-c", code]
        with subprocess.Popen(command, cwd=temp, env=env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, close_fds=True) as child:
            try:
                engine = Process(child)
                spec = design()
                settings = {k: spec[k] for k in ("seed", "context_limit", "memory_budget_gib")}
                settings.update(runtime=runtime_spec(), output_limit=cap)
                identity.update(engine.request(settings, 90))
                if sha(json_bytes(identity)) != WORKER_SHA:
                    raise ValueError("worker, assets, runtime or isolation differ from Phase 3A")
                yield engine, identity
            finally:
                child.stdin.close()
                if child.poll() is None:
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()


def check_manifest(manifest: dict, calls: list[dict]) -> None:
    if manifest["schedule_sha256"] != SCHEDULE_SHA or manifest["source"] not in (LOCAL, MOCK):
        raise ValueError("wrong calibration schedule or provenance")
    if manifest["source"] == LOCAL and (
            sha(json_bytes(manifest["worker"])) != WORKER_SHA
            or sha(json_bytes(manifest["inputs"])) != INPUT_SHA):
        raise ValueError("model or tokenization differs from the frozen calibration")
    spec = design() | {"output_limit": max(BLOCKS)}
    for info, call in zip(manifest["inputs"], calls, strict=True):
        _check_input(info, call["prompt"], spec)


def run(assets: Path, directory: Path, *, launch=worker) -> None:
    """Exclusive run. Reservations survive failures. No retries or resumption."""
    calls = schedule()
    if directory.exists():
        raise FileExistsError("recording already exists")
    for cap in BLOCKS:
        with launch(assets, cap) as (engine, identity):
            source = LOCAL if type(engine) is Process else MOCK
            if cap == BLOCKS[0]:
                manifest = {
                    "source": source, "worker": identity, "schedule_sha256": SCHEDULE_SHA,
                    "driver_python": platform.python_version(), "platform": platform.platform(),
                    "driver_sha256": {p.name: sha(p.read_bytes()) for p in Path(__file__).parent.glob("*.py")},
                    "inputs": [engine.tokenize(c["prompt"]) for c in calls],
                    "seed": design()["seed"], "blocks": BLOCKS, "time_limit_s": TIME_LIMIT_S,
                }
                check_manifest(manifest, calls)
                data = json_bytes(manifest, pretty=True)
                _initialize(directory, data)
                start = time.monotonic()
            elif identity != manifest["worker"] or source != manifest["source"]:
                raise ValueError("worker changed between blocks")

            spec = design() | {"output_limit": cap}
            with _ledger(directory, data, write=True) as db:
                for i, call in enumerate(calls):
                    if call["cap"] != cap:
                        continue
                    remaining = TIME_LIMIT_S - (time.monotonic() - start)
                    if remaining <= 0:
                        raise TimeoutError("calibration time exhausted")
                    timeout = min(spec["request_timeout_s"], remaining)
                    with db:
                        db.execute("INSERT INTO attempts VALUES (?, ?)", (i, call["call"]))
                    issued = time.monotonic()
                    try:
                        result = engine.generate(call["prompt"], timeout)
                        duration = time.monotonic() - issued
                        _check_result(result, manifest["inputs"][i], spec)
                    except Exception as exc:
                        _record(db, call["call"], Reply(failure=type(exc).__name__,
                                                       latency_ms=round(1000 * (time.monotonic() - issued), 3)))
                        raise
                    _record(db, call["call"], Reply(response=result, input_tokens=result["input"]["input_tokens"],
                                                    output_tokens=result["output_tokens"],
                                                    latency_ms=round(duration * 1000, 3)))
                    _within_limits(result, spec, duration)
                    if time.monotonic() - start > TIME_LIMIT_S:
                        raise TimeoutError("calibration time exhausted")
    write_new(directory / "timing.json", json_bytes({"elapsed_s": round(time.monotonic() - start, 3)}))


def replay(directory: Path) -> tuple[dict, list[dict], dict]:
    calls = schedule()
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    check_manifest(manifest, calls)
    with _ledger(directory, data, write=False) as db:
        records = _records(db, calls, BUDGET)
    timing = directory / "timing.json"
    return manifest, records, json.loads(timing.read_bytes()) if timing.exists() else {"elapsed_s": None}
