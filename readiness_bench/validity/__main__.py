"""One-command reproduction of the Phase 2A instrument audit."""

import argparse
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

from ..artifacts import generate, json_bytes, verify, write_new
from .cues import cue_rows, order_sensitivity
from .evaluation import Trial, evaluate, predict_file
from .generation import DESIGN, DISTRIBUTIONS, write_inputs
from .reports import csv_bytes, margin_rows, review, shortcut_rows
from .shortcuts import parse_prompt


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _baseline(path: Path, source: Path | None) -> int:
    if source is None:
        print("Reconstructing a separate, hash-pinned Phase 1 input copy in", path)
        generate(path)
        source = path
    else:
        print("Checking existing Phase 1 inputs read-only and copying them from", source)
    manifest = source / "manifest.json"
    if _digest(manifest) != DESIGN["phase1_manifest_sha256"]:
        raise ValueError("Phase 1 manifest differs from the original pilot")
    verify(source)
    metadata = json.loads(manifest.read_bytes())
    if source != path:
        path.mkdir()
        (path / "private").mkdir(mode=0o700)
        for name in ("manifest.json", *metadata["sha256"]):
            write_new(path / name, (source / name).read_bytes())
    return metadata["seed"]


def _check_schedule(trials: list[Trial]) -> dict[str, dict]:
    if len({t.key.id for t in trials}) != len(trials) or len({t.prompt for t in trials}) != len(trials):
        raise ValueError("overlapping IDs or prompt texts")
    events = set()
    sizes = Counter()
    for trial in trials:
        k = trial.key
        if k.layout == "coded" and not k.supplied and not k.guided:
            # Even relabeling or permuting a site cannot bypass the duplicate check.
            signature = tuple(sorted((r.kind, r.kg, r.kwh) for r in parse_prompt(trial.prompt).rows))
            if signature in events:
                raise ValueError("repeated site measurements")
            events.add(signature)
            sizes[trial.distribution] += 1
    if sizes != {"phase1": 30, "reference": 480, "challenge": 480}:
        raise ValueError("unexpected distribution sizes")
    return {name: {"sites": n, "requests": n * 8} for name, n in sizes.items()}


def reproduce(root: Path, phase1: Path | None = None) -> None:
    root.mkdir(parents=True, exist_ok=False)
    pilot = root / "phase1"
    pilot_seed = _baseline(pilot, phase1)
    batches = [(pilot, "phase1", pilot_seed)]
    for arm in DISTRIBUTIONS:
        for seed in DESIGN["development_seeds"]:
            directory = root / arm / str(seed)
            write_inputs(directory, arm, seed)
            batches.append((directory, arm, seed))

    print("Scoring deterministic strategies on synthetic prompts only. No inference.")
    for directory, _, _ in batches:
        predict_file(directory / "prompts.jsonl", directory / "predictions.jsonl")
    trials = [t for directory, arm, seed in batches for t in evaluate(directory, arm, seed)]
    sizes = _check_schedule(trials)
    scores = shortcut_rows(trials)
    cues = cue_rows(trials)
    findings = review(trials, scores, cues)
    reports = root / "reports"
    reports.mkdir()
    write_new(reports / "shortcuts.csv", csv_bytes(scores))
    write_new(reports / "cues.csv", csv_bytes(cues))
    write_new(reports / "margins.csv", csv_bytes(margin_rows(trials)))
    write_new(reports / "order_sensitivity.csv", csv_bytes(order_sensitivity(trials)))
    write_new(reports / "review.json", json_bytes(findings, pretty=True))
    hashes = {p.relative_to(root).as_posix(): _digest(p) for p in root.rglob("*") if p.is_file()}
    write_new(root / "manifest.json", json_bytes({
        "design": DESIGN, "counts": sizes, "sha256": hashes,
        "source": "synthetic deterministic strategies, no inference",
    }, pretty=True))
    for arm, counts in sizes.items():
        print(f"{arm}  {counts['sites']} sites, {counts['requests']} prompts")
        for r in scores:
            if (r["distribution"] == arm and r["seed"] == "pooled" and r["policy"] == "all"
                    and r["stratum"] == r["layout"] == "all"
                    and r["strategy"] in ("energy/abstain", "mean/abstain", "ratio/agree")):
                print(f"  {r['strategy']}  {r['correct']}/{r['scheduled']} ({r['success_pct']:.2f}%)")
    print("Supplied-policy discrimination screen", "PASS" if findings["discrimination_pass"] else "REVIEW")
    print("Cue flags for review", len(findings["nuisance_flags"]), "nuisance,",
          len(findings["magnitude_flags"]), "magnitude")
    print("Full reports in", reports)


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline Phase 2A benchmark validity audit")
    parser.add_argument("command", choices=["reproduce"])
    parser.add_argument("directory", nargs="?", type=Path, default=Path("runs/phase2a"))
    parser.add_argument("--phase1", type=Path, help="copy an existing verified pilot read-only")
    args = parser.parse_args()
    try:
        reproduce(args.directory, args.phase1)
    except FileExistsError as exc:
        parser.error(f"refusing to overwrite {exc.filename}")
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
