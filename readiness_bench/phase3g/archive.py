"""Write-once portable recordings, offline audits and paired comparison."""

import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.archive import digest
from ..experiment.pilot import sha
from ..phase3f.archive import audit as previous_audit
from ..phase3f.panel import verify_panel as previous_panel
from .analysis import score
from .panel import MODEL, PRIVATE, pin
from .dispatch import LOCAL, check, replay


def report(root, manifest, rows, timing):
    check(root, manifest, rows)
    return dict(model=MODEL, source=manifest["source"], records_sha256=sha(json_bytes(rows)),
                manifest_sha256=sha(json_bytes(manifest)), timing=timing, **score(root, rows))


def record(root: Path, ledger: Path, export: Path | None = None):
    manifest, rows, timing = replay(root, ledger)
    stats = report(root, manifest, rows, timing)
    if export is not None:
        export.mkdir(exist_ok=False, parents=True)
        for k, obj in (("run", manifest), ("score", stats), ("timing", timing)):
            write_new(export / f"{k}.json", json_bytes(obj, pretty=True))
        write_new(export / "responses.jsonl", jsonl(rows))
        write_new(export / "archive.sha256", (digest(export) + "\n").encode())
    return stats


def audit(root, folder):
    if digest(folder) != (folder / "archive.sha256").read_text().strip():
        raise ValueError("archive digest mismatch")
    manifest = json.loads((folder / "run.json").read_bytes())
    rows = list(map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines()))
    timing = json.loads((folder / "timing.json").read_bytes())
    stats = report(root, manifest, rows, timing)
    if stats["source"] != LOCAL or json_bytes(stats, pretty=True) != (folder / "score.json").read_bytes():
        raise ValueError("source or score mismatch")
    return stats, rows



def repeat_check(root: Path, folder: Path, prior: Path) -> dict:
    """Compare only the pre-specified exact repeats after validating both archives."""
    if digest(prior) != pin()["prior"]:
        raise ValueError("unexpected historical archive")
    with TemporaryDirectory() as temp:
        old_root = Path(temp) / "phase3f"
        previous_panel(old_root, create=True)
        _, original = previous_audit(old_root, MODEL, prior)
    before = {r["call"]: r for r in original}
    _, fresh = audit(root, folder)
    keys = map(json.loads, (root / PRIVATE).read_bytes().splitlines())
    counts, differences = Counter(), []
    for key, row in zip(keys, fresh, strict=True):
        if key["cue"] != key["origin"] or key["direction"] != "higher":
            continue
        old = before[key["source_call"]]
        if old["prompt_sha256"] != row["prompt_sha256"] or old["cap"] != row["cap"]:
            raise ValueError("historical prompt mismatch")
        counts["scheduled"] += 1
        if row["state"] != "completed" or old["state"] != "completed":
            diff = ["incomplete"]
        else:
            previous, current = [r["raw"]["response"] for r in (old, row)]
            fields = ("input", "text", "finish", "output_tokens")
            diff = [k for k in fields if previous[k] != current[k]]
            counts["completed"] += 1
            counts.update("same_" + k for k in fields if k not in diff)
        if diff:
            differences.append(dict(call=row["call"], prior_call=old["call"], fields=diff))
    return dict(prior=digest(prior), current=digest(folder), counts=dict(counts), differences=differences)
