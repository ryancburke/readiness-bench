"""An exclusive, write-ahead MOCK journal. No runtime, adapter or arbitrary response import."""

from collections import Counter
import json
import os
from pathlib import Path

from ..artifacts import json_bytes
from ..phase4c1.analysis import Mock
from . import COMMIT, LIMITS, MODELS, N, PLAN, TOTAL, require, sha

FAULTS = ("complete", "interrupt", "timeout", "cap", "memory", "transport", "block", "identity")
SCHEDULE_SHA = "fe575b061948aaa23051edc57cf12cf3789b547fef2bec868a8aeb9180c166fa"


def mock_text(text: str) -> str:
    """Fixed test double. Its only argument is one public user string."""
    require(type(text) is str, "expected plain prompt")
    return ("A", "B", "REVIEW", "NONE", "INSUFFICIENT", "B.", "1 2", "YES YES")[int(sha(text.encode())[:4],16) % 8]


def violation(receipt, slot):
    """Classify a completed reservation without consulting an answer or grading a label."""
    for field in ("latency_ms", "block_elapsed_ms", "peak_bytes", "input_tokens", "output_tokens"):
        require(type(receipt[field]) is int and receipt[field] >= 0, "invalid telemetry")
    if any(receipt[f] != slot[f] for f in ("id", "model", "slot", "wrapped_sha256", "input_tokens")):
        return "identity"
    if receipt["latency_ms"] > LIMITS["request_ms"]:
        return "timeout"
    if receipt["block_elapsed_ms"] > LIMITS["block_ms"]:
        return "block"
    if receipt["peak_bytes"] > LIMITS["memory_bytes"]:
        return "memory"
    if receipt["finish"] == "length" or receipt["output_tokens"] > LIMITS["max_output"]:
        return "cap"
    if (receipt["finish"] != "stop" or not isinstance(receipt["text"], str)
            or receipt["output_tokens"] < 1 or receipt["error"] is not None):
        return "transport"
    return None


def fake_receipt(slot, text, fault):
    """Programmed resource values exercise limits. These are never timing observations."""
    row = {f: slot[f] for f in ("slot", "id", "model", "wrapped_sha256", "input_tokens")}
    elapsed = 1000 + ((slot["slot"]-1) % N + 1)*12
    row.update(text=mock_text(text), finish="stop", error=None, latency_ms=10, block_elapsed_ms=elapsed,
               output_tokens=2, reasoning_tokens=None, peak_bytes=1024)
    if fault == "timeout":
        row.update(latency_ms=90001, block_elapsed_ms=elapsed+90001)
    elif fault == "block":
        row.update(block_elapsed_ms=10800001)
    elif fault == "memory":
        row.update(peak_bytes=(12 << 30)+1)
    elif fault == "cap":
        row.update(finish="length", output_tokens=96)
    elif fault == "transport":
        row.update(finish="error", text=None, output_tokens=0, error="MOCK transport unavailable")
    elif fault == "identity":
        row.update(wrapped_sha256="0"*64)
    return row


def events(public: bytes, schedule: bytes, scenario: str):
    """Advance past a reservation only after its consumer has committed it."""
    require(scenario in FAULTS and sha(schedule) == SCHEDULE_SHA, "unknown scenario or schedule")
    prompts = list(map(json.loads, public.splitlines()))
    require(len(prompts) == N, "wrong prompt count")
    slots = list(map(json.loads, schedule.splitlines()))
    require(len(slots) == TOTAL, "wrong schedule size")
    for j, slot in enumerate(slots):
        msg = prompts[j % N]
        require(set(msg) == {"prompt", "id"} and msg["id"] == slot["id"] and
                sha(msg["prompt"].encode()) == slot["prompt_sha256"] and slot["slot"] == j+1
                and slot["model"] == MODELS[j//N], "unbound prompt or model")
    yield dict(event="open", source="MOCK_ONLY", lock=COMMIT, schedule=SCHEDULE_SHA,
               version=PLAN["version"], scenario=scenario, slots=TOTAL, limits=LIMITS)
    for j, slot in enumerate(slots):
        yield dict(event="reserve", slot=j+1, model=slot["model"], id=slot["id"])
        # Deterministic failure at the third request. Interrupted reservations stay open.
        fault = scenario if j == 2 else "complete"
        if fault == "interrupt":
            return
        response = fake_receipt(slot, prompts[j % N]["prompt"], fault)
        reason = violation(response, slot)
        yield dict(event="receipt", **response, breach=reason)
        if reason:
            return
        if (j+1) % N == 0:
            yield dict(event="close_block", model=slot["model"], slots=N)
    yield dict(event="close", slots=TOTAL)


def record(path: Path, public: bytes, schedule: bytes, scenario: str):
    """Single writer, new path only. No resume operation or retry."""
    with path.open("xb") as stream:
        for event in events(public, schedule, scenario):
            stream.write(json_bytes(event))
            stream.flush()
            os.fsync(stream.fileno())


def replay(raw: bytes, public: bytes, schedule: bytes, scenario: str):
    """Accept only the canonical synthetic stream or an exact prefix after a crash."""
    rows = iter(raw.splitlines(keepends=True))
    reserved = closed = 0
    complete = False
    pending = breach = None
    replies, issues = {}, Counter()
    for expected in events(public, schedule, scenario):
        line = next(rows, None)
        if line is None:
            break
        encoded = json_bytes(expected)
        if not line.endswith(b"\n"):
            require(encoded.startswith(line), "corrupted partial write")
            breach = "torn_write"
            break
        require(line == encoded, "changed, duplicate or reordered mock event")
        if expected["event"] == "reserve":
            require(pending is None and expected["slot"] == reserved+1, "invalid reservation")
            reserved += 1
            pending = expected["model"], expected["id"]
        elif expected["event"] == "receipt":
            require(pending == (expected["model"], expected["id"]) and pending not in replies, "wrong receipt")
            breach = expected["breach"]
            replies[pending] = Mock(state="failed") if breach else Mock(expected["text"])
            issues[breach or "completed"] += 1
            pending = None
        elif expected["event"] == "close_block":
            closed += 1
        elif expected["event"] == "close":
            complete = True
    require(next(rows, None) is None, "events after stop")
    if pending:
        issues["interrupted"] += 1
    issues["missing"] = TOTAL - reserved
    require(issues.total() == TOTAL, "lost scheduled calls")
    if complete:
        require(not breach and not pending and closed == len(MODELS) and len(replies) == TOTAL,
                "incomplete close")
    receipt = dict(source="MOCK_ONLY", model_calls=0, reserved=reserved, closed_blocks=closed,
                   pending=pending, scheduled=TOTAL, outcomes=issues, stop=breach or ("closed" if complete else "incomplete"),
                   scoring_allowed_for_mock=complete, journal_sha256=sha(raw))
    # No partial score and no intermediate access to replies through replay.
    return receipt, replies if complete else None
