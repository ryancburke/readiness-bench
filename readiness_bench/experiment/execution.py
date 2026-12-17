"""One local, append-only MOCK ledger per run. No private artifact is opened here."""

import fcntl
import json
import math
import platform
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from ..artifacts import json_bytes, write_new
from .pilot import PANELS, PIN, public_schedule, sha
from .sampling import DESIGN

MOCKS = ("always-a", "abstain", "invalid", "timeout", "mixed")


@dataclass(frozen=True)
class Model:
    identifier: str
    provider: str = "MOCK"
    revision: str = "mock-v1"
    reasoning: str = "none"
    temperature: float = 0.0
    top_p: float = 1.0
    seed: int = 0
    context_limit: int = 2048
    output_limit: int = 32
    tools: bool = False


@dataclass(frozen=True)
class Config:
    model: Model
    panel: str
    budget: int
    repeats: int = 1
    staged: bool = False

    def validate(self) -> None:
        m = self.model
        if (m.identifier not in MOCKS or json_bytes(asdict(m)) != json_bytes(asdict(Model(m.identifier)))
                or self.panel not in PANELS):
            raise ValueError("Phase 2C accepts only frozen MOCK configurations")
        if type(self.staged) is not bool or (self.staged and self.panel not in ("factorial", "expanded", "full")):
            raise ValueError("staging requires a nested panel")
        if type(self.budget) is not int or self.budget < 0:
            raise ValueError("an explicit nonnegative request budget is required")
        if type(self.repeats) is not int or not 1 <= self.repeats <= 100:
            raise ValueError("repeats must be between 1 and 100")


@dataclass(frozen=True)
class Reply:
    response: object = None
    failure: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    reasoning_tokens: int | None = None
    latency_ms: float | None = None
    estimated_cost_usd: float | None = None
    measured_cost_usd: float | None = None


class Adapter(Protocol):
    def send(self, prompt: str) -> Reply: ...


@dataclass(frozen=True)
class Mock:
    identifier: str

    def send(self, prompt: str) -> Reply:
        mode = self.identifier
        if mode == "mixed":
            mode = MOCKS[int(sha(prompt.encode())[:8], 16) % 4]
        if mode == "timeout":
            return Reply(failure="timeout")
        return Reply({"always-a": "A", "abstain": "INSUFFICIENT", "invalid": " A or B?\n"}[mode])


def plan(pilot: Path, config: Config, run_id: str) -> tuple[dict, list[dict]]:
    config.validate()
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run identifier required")
    inputs = public_schedule(pilot, config.panel)
    # A byte bound for the stub, never a tokenizer estimate for a real configuration.
    max_bytes = max(len(row["prompt"].encode()) for row in inputs)
    if max_bytes + config.model.output_limit > config.model.context_limit:
        raise ValueError("MOCK context bound exceeded")
    calls = [{**row, "trial": trial, "call": f"{row['id']}.{trial}"}
             for trial in range(1, config.repeats + 1) for row in inputs]
    if config.staged:
        stages = ("minimal", "factorial", "expanded", "full")
        calls.sort(key=lambda c: next(i for i, stage in enumerate(stages)
                                      if c["condition"] in PANELS[stage]))
    manifest = {
        "schema": "mock-run-v1", "run_id": run_id, "config": asdict(config),
        "pilot": PIN.read_text().strip(), "prompt_version": DESIGN["version"],
        "scheduled": len(calls), "max_attempts": min(config.budget, len(calls)),
        "retries": 0, "max_prompt_bytes": max_bytes,
        "schedule_sha256": sha(json_bytes([{k: v for k, v in c.items() if k != "prompt"} for c in calls])),
        "runtime": {"python": platform.python_version(), "system": platform.system(),
                    "architecture": platform.machine(), "driver_sha256": sha(Path(__file__).read_bytes())},
    }
    return manifest, calls


def _initialize(directory: Path, manifest: bytes) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    write_new(directory / "run.json", manifest)
    with closing(sqlite3.connect(directory / "ledger.sqlite")) as db, db:
        db.executescript("""
            CREATE TABLE binding(hash TEXT PRIMARY KEY NOT NULL);
            CREATE TABLE attempts(seq INTEGER PRIMARY KEY, call TEXT UNIQUE NOT NULL);
            CREATE TABLE raw(call TEXT PRIMARY KEY NOT NULL REFERENCES attempts(call),
                             body BLOB NOT NULL, digest TEXT NOT NULL);
            CREATE TRIGGER bind_once BEFORE INSERT ON binding WHEN EXISTS(SELECT 1 FROM binding)
                BEGIN SELECT RAISE(ABORT, 'already bound'); END;
            CREATE TRIGGER reserve_once BEFORE INSERT ON attempts
                WHEN EXISTS(SELECT 1 FROM attempts WHERE seq=NEW.seq OR call=NEW.call)
                BEGIN SELECT RAISE(ABORT, 'duplicate reservation'); END;
            CREATE TRIGGER record_once BEFORE INSERT ON raw
                WHEN EXISTS(SELECT 1 FROM raw WHERE call=NEW.call)
                BEGIN SELECT RAISE(ABORT, 'duplicate recording'); END;
        """)
        db.execute("INSERT INTO binding VALUES (?)", (sha(manifest),))
        for table in ("binding", "attempts", "raw"):
            for action in ("UPDATE", "DELETE"):
                db.execute(f"""CREATE TRIGGER {table}_{action} BEFORE {action} ON {table}
                               BEGIN SELECT RAISE(ABORT, 'append only'); END""")


@contextmanager
def _ledger(directory: Path, manifest: bytes, *, write: bool):
    with (directory / "run.json").open("rb") as lock:
        fcntl.flock(lock, (fcntl.LOCK_EX if write else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        if lock.read() != manifest:
            raise ValueError("configuration or environment drift")
        uri = (directory / "ledger.sqlite").resolve().as_uri() + ("?mode=rw" if write else "?mode=ro")
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            if db.execute("SELECT hash FROM binding").fetchall() != [(sha(manifest),)]:
                raise ValueError("run binding mismatch")
            yield db


def _validate_reply(reply: Reply) -> None:
    if reply.failure is not None and (not isinstance(reply.failure, str) or not reply.failure.strip()
                                      or reply.response is not None):
        raise ValueError("malformed failure")
    for value in (reply.input_tokens, reply.output_tokens, reply.reasoning_tokens):
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("invalid token count")
    for value in (reply.latency_ms, reply.measured_cost_usd, reply.estimated_cost_usd):
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError("invalid cost or latency")


def _record(db: sqlite3.Connection, call: str, reply: Reply) -> None:
    _validate_reply(reply)
    body = json_bytes(asdict(reply))
    with db:
        db.execute("INSERT INTO raw VALUES (?, ?, ?)", (call, body, sha(call.encode() + body)))


def _records(db: sqlite3.Connection, calls: list[dict], limit: int) -> list[dict]:
    attempts = db.execute("SELECT seq, call FROM attempts ORDER BY seq").fetchall()
    if len(attempts) > limit or attempts != [(i, c["call"]) for i, c in enumerate(calls[:len(attempts)])]:
        raise ValueError("duplicate, out-of-order or over-budget attempt")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("orphaned recording")
    replies = {}
    for call, body, digest in db.execute("SELECT call, body, digest FROM raw"):
        if sha(call.encode() + body) != digest:
            raise ValueError("corrupt raw reply")
        reply = Reply(**json.loads(body))
        _validate_reply(reply)
        if json_bytes(asdict(reply)) != body:
            raise ValueError("malformed raw reply")
        replies[call] = asdict(reply)
    records = []
    for i, c in enumerate(calls):
        raw = replies.get(c["call"])
        if raw is None:
            state = "interrupted" if i < len(attempts) else "missing"
        else:
            state = "failed" if raw["failure"] else "completed"
        records.append({k: v for k, v in c.items() if k != "prompt"} |
                       {"state": state, "raw": raw, "retry_history": []})
    return records


def _summary(manifest: dict, rows: list[dict]) -> dict:
    counts = {k: sum(row["state"] == k for row in rows)
              for k in ("completed", "failed", "interrupted", "missing")}
    attempted = len(rows) - counts["missing"]
    return {"source": "MOCK", "manifest": manifest, "attempted": attempted, **counts,
            "budget_exhausted": attempted == manifest["config"]["budget"] and attempted < len(rows),
            "records_sha256": sha(json_bytes(rows))}


def run(pilot: Path, directory: Path, config: Config, *, resume: bool = False,
        dry_run: bool = False, stop_after: int | None = None) -> dict:
    if stop_after is not None and (type(stop_after) is not int or stop_after < 0):
        raise ValueError("stop-after must be a nonnegative integer")
    manifest, calls = plan(pilot, config, directory.name)
    data = json_bytes(manifest, pretty=True)
    if dry_run:
        if resume:
            raise ValueError("choose a new dry run or resume")
        return {"source": "MOCK", "dry_run": True, "manifest": manifest}
    if not resume:
        _initialize(directory, data)
    limit = manifest["max_attempts"]
    adapter: Adapter = Mock(config.model.identifier)
    with _ledger(directory, data, write=True) as db:
        previous = _records(db, calls, limit)
        start = sum(r["state"] != "missing" for r in previous)
        end = limit if stop_after is None else min(limit, start + stop_after)
        for i in range(start, end):
            call = calls[i]
            # Commit before dispatch. A crash consumes the slot. Never guess whether it ran.
            with db:
                db.execute("INSERT INTO attempts VALUES (?, ?)", (i, call["call"]))
            try:
                reply = adapter.send(call["prompt"])
            except Exception as exc:
                reply = Reply(failure="adapter/" + type(exc).__name__)
            _record(db, call["call"], reply)
        return _summary(manifest, _records(db, calls, limit))


def replay(pilot: Path, directory: Path) -> tuple[dict, list[dict]]:
    """Read-only verification, including an incomplete or cancelled run. Never dispatch."""
    data = (directory / "run.json").read_bytes()
    manifest = json.loads(data)
    settings = manifest["config"].copy()
    model = Model(**settings.pop("model"))
    config = Config(model=model, **settings)
    expected, calls = plan(pilot, config, manifest["run_id"])
    # Archived runtime metadata travels with the run. Only resume needs the same machine settings.
    expected["runtime"] = manifest["runtime"]
    if json_bytes(expected, pretty=True) != data:
        raise ValueError("inconsistent run manifest")
    with _ledger(directory, data, write=False) as db:
        rows = _records(db, calls, manifest["max_attempts"])
    return _summary(manifest, rows), rows
