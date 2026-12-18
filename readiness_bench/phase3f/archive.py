"""Write-once portable recordings, offline audits and paired comparison."""

import json
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.archive import digest
from ..experiment.pilot import sha
from .analysis import compare, observations, score
from .design import MODELS
from .dispatch import LOCAL, check, replay


def report(root, model, manifest, rows, timing):
    check(root, model, manifest, rows)
    return dict(model=model, source=manifest["source"], records_sha256=sha(json_bytes(rows)),
                manifest_sha256=sha(json_bytes(manifest)), timing=timing, **score(root, rows))


def record(root: Path, model: str, ledger: Path, export: Path | None = None):
    manifest, rows, timing = replay(root, model, ledger)
    stats = report(root, model, manifest, rows, timing)
    if export is not None:
        export.mkdir(exist_ok=False, parents=True)
        for k, obj in (("run", manifest), ("score", stats), ("timing", timing)):
            write_new(export / f"{k}.json", json_bytes(obj, pretty=True))
        write_new(export / "responses.jsonl", jsonl(rows))
        write_new(export / "archive.sha256", (digest(export) + "\n").encode())
    return stats


def audit(root, model, folder):
    if digest(folder) != (folder / "archive.sha256").read_text().strip():
        raise ValueError("archive digest mismatch")
    manifest = json.loads((folder / "run.json").read_bytes())
    rows = list(map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines()))
    timing = json.loads((folder / "timing.json").read_bytes())
    stats = report(root, model, manifest, rows, timing)
    if stats["source"] != LOCAL or json_bytes(stats, pretty=True) != (folder / "score.json").read_bytes():
        raise ValueError("source or score mismatch")
    return stats, rows


def compare_archives(root, folder):
    records = [audit(root, m, folder / m)[1] for m in MODELS]
    if any(len({r[k] for r in aligned}) != 1
           for aligned in zip(*records, strict=True) for k in ("call", "prompt_sha256", "cap")):
        raise ValueError("unpaired schedules")
    comparison = compare({m: observations(root, rows) for m, rows in zip(MODELS, records, strict=True)})
    return dict(source=LOCAL, digests={m: digest(folder / m) for m in MODELS}, **comparison)
