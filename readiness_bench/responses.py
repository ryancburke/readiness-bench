"""Offline recorded-response replay. No model adapters."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Collection

from .artifacts import jsonl, verify, write_new
from .reference import ABSTAIN

MOCKS = ("always-a", "always-abstain", "oracle")
RECORDED = "RECORDED"
SOURCES = (RECORDED, *(f"MOCK/{mode}" for mode in MOCKS))


@dataclass(frozen=True)
class Responses:
    source: str
    records: dict[str, dict]


def _unique_object(pairs: list[tuple]) -> dict:
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON field {key!r}")
        obj[key] = value
    return obj


def _reject_constant(value: str) -> None:
    raise ValueError(f"invalid JSON number {value}")


def parse(data: bytes, ids: Collection[str]) -> Responses:
    """Reject ambiguous envelopes. Retain all response values, including non-strings."""
    records = {}
    source = None
    for number, line in enumerate(data.splitlines(), start=1):
        try:
            row = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object,
                             parse_constant=_reject_constant)
            if not isinstance(row, dict):
                raise ValueError("expected an object")
            label = row.get("source", RECORDED)
            if label not in SOURCES:
                raise ValueError("unknown source")
            if source is not None and label != source:
                raise ValueError("mixed response sources")
            source = label
            rid = row.get("id")
            if not isinstance(rid, str) or rid not in ids:
                raise ValueError(f"unknown request ID {rid!r}")
            if rid in records:
                raise ValueError(f"duplicate request ID {rid!r}")
            fields = set(row) - {"id", "source"}
            if fields == {"error"}:
                if not isinstance(row["error"], str) or not row["error"].strip():
                    raise ValueError("error must be a nonempty string")
            elif fields != {"response"}:
                raise ValueError("expected exactly one response or error field")
            records[rid] = row
        except ValueError as exc:
            raise ValueError(f"response line {number}: {exc}") from exc
    return Responses(source or RECORDED, records)


def _constant_stub(prompt: str, mode: str) -> str:
    """The entire visible input is a single string. Neither stub needs its content."""
    return {"always-a": "A", "always-abstain": ABSTAIN}[mode]


def replay(directory: Path, output: Path, *, mock: str | None = None,
           recorded: Path | None = None) -> Responses:
    if (mock is None) == (recorded is None):
        raise ValueError("select exactly one MOCK or recorded source")
    answers = verify(directory)
    prompts = (directory / "prompts.jsonl").read_bytes().splitlines()
    schedule = [json.loads(row) for row in prompts]
    if recorded is not None:
        responses = parse(recorded.read_bytes(), answers)
    else:
        if mock not in MOCKS:
            raise ValueError("unknown MOCK")
        label = f"MOCK/{mock}"
        records = {}
        for row in schedule:
            rid = row["id"]
            # The oracle is a scorer self-test, never a prompt-consuming stub.
            if mock == "oracle":
                reply = answers[rid].expected
            else:
                reply = _constant_stub(row["prompt"], mock)
            records[rid] = {"id": rid, "response": reply, "source": label}
        responses = Responses(label, records)
    # Omitted IDs stay absent. The full answer schedule supplies the denominator.
    records = responses.records
    write_new(output, jsonl(records[p["id"]] for p in schedule if p["id"] in records))
    return responses
