"""Deterministic, separate prompt, reference and provenance files."""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from random import Random
from typing import Iterable

from .diagnostics import diagnostics
from .generation import DESIGN, generate_sites
from .prompts import CONDITIONS, render
from .reference import expected_action, stratum, verified_reference


@dataclass(frozen=True)
class Answer:
    id: str
    site: int
    stratum: str
    layout: str
    supplied: bool
    guided: bool
    expected: str


def json_bytes(value: object, *, pretty: bool = False) -> bytes:
    text = json.dumps(value, sort_keys=True, allow_nan=False, indent=2 if pretty else None)
    return (text + "\n").encode("utf-8")


def jsonl(records: Iterable[dict]) -> bytes:
    return b"".join(json_bytes(record) for record in records)


def write_new(path: Path, data: bytes) -> None:
    with path.open("xb") as stream:
        stream.write(data)


def _build(split: str, seed: int) -> dict[str, bytes]:
    if split != "custom" and DESIGN["seeds"].get(split) != seed:
        raise ValueError("unrecognized split or mismatched seed")
    prompts = []
    answers = {}
    audit = []
    lengths = {cell: [] for cell in CONDITIONS}
    cases = [(site, verified_reference(site)) for site in generate_sites(seed)]
    for number, (site, results) in enumerate(cases, start=1):
        audit.append({
            "site": number,
            "policy": site.policy,
            "runs": [row._asdict() for row in site.runs],
            "reference": {rule: result._asdict() for rule, result in results.items()},
        })
        for layout, supplied, guided in CONDITIONS:
            visible = site.policy if supplied else None
            prompt = render(site.runs, layout, visible, guided)
            lengths[layout, supplied, guided].append(len(prompt))
            # Bind a response to these exact prompt bytes, never to the hidden key.
            identity = f"{DESIGN['version']}\n{seed}\n{prompt}".encode("utf-8")
            request_id = hashlib.sha256(identity).hexdigest()[:32]
            if request_id in answers:
                raise ValueError(f"duplicate request ID {request_id}")
            prompts.append({"id": request_id, "prompt": prompt})
            answers[request_id] = Answer(
                request_id, number, stratum(results), layout, supplied, guided,
                expected_action(results, visible),
            )

    Random(f"{seed}:schedule").shuffle(prompts)
    files = {
        "prompts.jsonl": jsonl(prompts),
        "private/answers.jsonl": jsonl(asdict(answer) for answer in answers.values()),
        "private/sites.jsonl": jsonl(audit),
        "private/diagnostics.json": json_bytes(diagnostics(cases, lengths), pretty=True),
    }
    manifest = {
        "design": DESIGN,
        "split": split,
        "seed": seed,
        "sites": len(audit),
        "requests": len(prompts),
        "sha256": {name: hashlib.sha256(data).hexdigest() for name, data in files.items()},
    }
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    return files


def generate(directory: Path, split: str = "pilot", seed: int | None = None) -> None:
    if seed is None:
        seed = DESIGN["seeds"][split]
    else:
        split = "custom"
    files = _build(split, seed)
    directory.mkdir(parents=True, exist_ok=False)
    (directory / "private").mkdir(mode=0o700)
    for name, data in files.items():
        write_new(directory / name, data)


def verify(directory: Path) -> dict[str, Answer]:
    """Regenerate from the declared seed and require byte equality before scoring."""
    manifest = json.loads((directory / "manifest.json").read_bytes())
    if not isinstance(manifest, dict) or type(manifest.get("seed")) is not int:
        raise ValueError("invalid experiment manifest or seed")
    if not isinstance(manifest.get("split"), str):
        raise ValueError("invalid experiment split")
    files = _build(manifest["split"], manifest["seed"])
    for name, data in files.items():
        if (directory / name).read_bytes() != data:
            raise ValueError(f"regeneration mismatch for {name}")
    records = files["private/answers.jsonl"].splitlines()
    answers = (Answer(**json.loads(line)) for line in records)
    return {answer.id: answer for answer in answers}
