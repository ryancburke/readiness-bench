"""Portable records. Verify and score without MLX or the original ledger."""

import json
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from .analysis import compare, interface_score, observations, panel_report, usage
from .dispatch import LOCAL, check_rows
from .panel import public

FILES = ("run.json", "responses.jsonl", "timing.json", "score.json")


def digest(folder: Path) -> str:
    return sha(json_bytes({k: sha((folder / k).read_bytes()) for k in FILES}))


def report(root, block, manifest, rows, timing):
    check_rows(block, public(root, block), manifest, rows)
    stats = interface_score(rows) if block == "interface" else panel_report(observations(root, rows))
    return dict(block=block, source=manifest["source"], records_sha256=sha(json_bytes(rows)),
                manifest_sha256=sha(json_bytes(manifest)), timing=timing, usage=usage(rows), **stats)


def export(root, block, folder, recording):
    manifest, rows, timing = recording
    result = report(root, block, manifest, rows, timing)
    folder.mkdir(exist_ok=False, parents=True)
    write_new(folder / "run.json", json_bytes(manifest, pretty=True))
    write_new(folder / "responses.jsonl", jsonl(rows))
    write_new(folder / "timing.json", json_bytes(timing))
    write_new(folder / "score.json", json_bytes(result, pretty=True))
    write_new(folder / "archive.sha256", (digest(folder) + "\n").encode())
    return result


def audit(root, block, folder):
    if digest(folder) != (folder / "archive.sha256").read_text().strip():
        raise ValueError("archive digest mismatch")
    manifest = json.loads((folder / "run.json").read_bytes())
    rows = list(map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines()))
    timing = json.loads((folder / "timing.json").read_bytes())
    result = report(root, block, manifest, rows, timing)
    if result["source"] != LOCAL or json_bytes(result, pretty=True) != (folder / "score.json").read_bytes():
        raise ValueError("score or source mismatch")
    return result, rows


def compare_archives(root, folder):
    check, _ = audit(root, "interface", folder / "interface")
    small, s = audit(root, "4b", folder / "4b")
    large, l = audit(root, "14b", folder / "14b")
    if any(a["call"] != b["call"] or a["prompt_sha256"] != b["prompt_sha256"]
           for a, b in zip(s, l, strict=True)):
        raise ValueError("different paired evidence")
    estimates = compare(observations(root, s), observations(root, l))
    return {"source": LOCAL, "digests": {k: digest(folder / k) for k in ("interface", "4b", "14b")},
            "comparison": estimates, "4b": small, "14b": large, "interface": check}
