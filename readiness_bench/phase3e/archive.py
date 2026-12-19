"""Write-once portable recordings, offline audits and paired comparison."""

import json
from collections import Counter
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.archive import digest
from ..experiment.pilot import sha
from ..comparison.analysis import interface_score, usage
from ..phase3d.analysis import compare, observations, score
from ..phase3d.archive import audit as audit_qwen
from ..phase3d.design import MODELS
from .dispatch import LOCAL, check, replay
from .runtime import pins


def report(root, block, manifest, rows, timing):
    check(root, block, manifest, rows)
    stats = (interface_score(rows) | dict(usage=usage(rows))) if block == "interface" else score(root, rows)
    return dict(block=block, source=manifest["source"], records_sha256=sha(json_bytes(rows)),
                manifest_sha256=sha(json_bytes(manifest)), timing=timing, **stats)


def record(root: Path, block: str, ledger: Path, export: Path | None = None):
    manifest, rows, timing = replay(root, block, ledger)
    stats = report(root, block, manifest, rows, timing)
    if export is not None:
        export.mkdir(exist_ok=False, parents=True)
        for k, obj in (("run", manifest), ("score", stats), ("timing", timing)):
            write_new(export / f"{k}.json", json_bytes(obj, pretty=True))
        write_new(export / "responses.jsonl", jsonl(rows))
        write_new(export / "archive.sha256", (digest(export) + "\n").encode())
    return stats


def audit(root, block, folder):
    if digest(folder) != (folder / "archive.sha256").read_text().strip():
        raise ValueError("archive digest mismatch")
    manifest = json.loads((folder / "run.json").read_bytes())
    rows = list(map(json.loads, (folder / "responses.jsonl").read_bytes().splitlines()))
    timing = json.loads((folder / "timing.json").read_bytes())
    stats = report(root, block, manifest, rows, timing)
    if stats["source"] != LOCAL or json_bytes(stats, pretty=True) != (folder / "score.json").read_bytes():
        raise ValueError("source or score mismatch")
    return stats, rows


def paired(baseline: str, prior: dict, gemma: dict) -> dict:
    """Reuse the frozen 3D estimator with Qwen on the left and Gemma on the right."""
    if baseline not in MODELS:
        raise ValueError("unrecognized Qwen configuration")
    result = compare(prior, gemma)
    suffixes = {"4b": baseline, "14b": "gemma", "14b-4b": f"gemma-{baseline}",
                "interaction": "interaction"}
    effects = {}
    for key, value in result["contrasts_pp"].items():
        name, _, suffix = key.rpartition(".")
        effects[key if key == "substitution" else f"{name}.{suffixes[suffix]}"] = value
    return dict(sites=result["sites"], contrasts_pp=effects)


def token_deltas(root: Path, inputs: list[dict]) -> dict:
    """Counts of within-factory length changes over the entire scheduled panel."""
    keys = map(json.loads, (root / "private/key.jsonl").read_bytes().splitlines())
    fields = ("site", "schema", "compute", "rule", "variant")
    lengths = {tuple(k[f] for f in fields): item["input_tokens"]
               for k, item in zip(keys, inputs, strict=True)}
    deltas = {}
    for i, base in enumerate(("coded", "raw", "ALL", "base"), 1):
        for other in sorted({k[i] for k in lengths} - {base}):
            counts = Counter(n - lengths[k[:i] + (base,) + k[i+1:]]
                             for k, n in lengths.items() if k[i] == other)
            deltas[f"{other}-{base}"] = {str(d): n for d, n in counts.items()}
    return deltas


def compare_archives(root: Path, folder: Path, baselines: Path, controls: Path) -> dict:
    audit(controls, "interface", folder / "interface")
    _, rows = audit(root, "panel", folder / "panel")
    manifests = [json.loads((folder / k / "run.json").read_bytes()) for k in ("interface", "panel")]
    if manifests[0]["worker"] != manifests[1]["worker"]:
        raise ValueError("configuration changed between blocks")
    gemma = observations(root, rows)
    comparisons = {}
    digests = {b: digest(folder / b) for b in ("interface", "panel")}
    for model in MODELS:
        digests[model] = digest(baselines / model)
        if digests[model] != pins()["baselines"][model]:
            raise ValueError("different Phase 3D recording")
        _, old = audit_qwen(root, model, baselines / model)
        if any(a[k] != b[k] for a, b in zip(old, rows, strict=True) for k in ("call", "prompt_sha256", "cap")):
            raise ValueError("unpaired schedules")
        comparisons[model] = paired(model, observations(root, old), gemma)
    return dict(source=LOCAL, digests=digests, comparisons=comparisons,
                interaction="Qwen gain minus Gemma gain",
                substitution="Gemma coded raw minus Qwen named rates, supplied policies",
                token_deltas=token_deltas(root, manifests[1]["inputs"]))
