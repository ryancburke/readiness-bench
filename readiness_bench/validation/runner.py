"""Orchestrate the offline audit without modifying either earlier study."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes, write_new
from ..validity.__main__ import reproduce as phase2a
from ..validity.reports import csv_bytes
from .analysis import accuracy, compare, margins, presentations, tie_sensitivity
from .associations import audit, type_order_check
from .grading import fault_matrix, simulated_screens
from .review import write_packet
from .sampling import DESIGN, check_design, generate
from .schedule import index, records, run_controls, validate_batch, write_batch


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root: Path, expected: str) -> dict:
    manifest = root / "manifest.json"
    if digest(manifest) != expected:
        raise ValueError(f"unrecognized manifest in {root}")
    metadata = json.loads(manifest.read_bytes())
    for name, fingerprint in metadata["sha256"].items():
        if digest(root / name) != fingerprint:
            raise ValueError(f"changed artifact {name}")
    return metadata


def prior_signatures(root: Path) -> set[tuple]:
    manifest = verify(root, DESIGN["phase2a_manifest"])
    verify(root / "phase1", DESIGN["phase1_manifest"])
    return {
        tuple(sorted((r["kind"], r["kg"], r["kwh"]) for r in site["runs"]))
        for name in manifest["sha256"] if name.endswith("/private/sites.jsonl")
        for site in records(root / name)
    }


def reproduce(root: Path, baseline: Path | None = None) -> str:
    if root.exists():
        raise FileExistsError(17, "refusing to overwrite", str(root))
    with TemporaryDirectory() as temp:
        if baseline is None:
            print("Reconstructing both frozen studies in temporary storage.")
            baseline = Path(temp) / "baseline"
            phase2a(baseline)
        old = prior_signatures(baseline)
    if len(old) != 990:
        raise ValueError("unexpected historical site count")
    print("Both earlier manifests verified. Starting Phase 2B without inference.", flush=True)
    root.mkdir(parents=True)
    draws, sites, seen = {}, [], set()
    for seed in DESIGN["seeds"]:
        batch, draws[str(seed)] = generate(seed)
        sites.extend(batch)
    check_design(sites, DESIGN["seeds"])
    if any(tuple(sorted((r.kind, r.kg, r.kwh) for r in c.site.runs)) in old for c in sites):
        raise ValueError("overlap with earlier study")

    observations, samples = [], {}
    for seed in DESIGN["seeds"]:
        batch = [c for c in sites if c.seed == seed]
        path = root / str(seed)
        write_batch(path, batch, seen)
        run_controls(path)
        rows = validate_batch(path, batch)
        observations.extend(rows)
        controls = index(path / "controls/totals.jsonl", "response")
        for t in rows:
            if t.key.primary and t.key.order == "original" and not t.key.swapped:
                samples[t.key.totals] = controls[t.key.totals]
        print(f"Seed {seed} verified {len(batch)} sites and {len(batch) * 96} prompts.", flush=True)

    write_packet(root, observations)
    reports = root / "reports"
    reports.mkdir()
    pairs, gaps = margins(sites)
    comparisons, findings = compare(observations)
    cues, flags = audit(observations)
    sensitivity = presentations(observations)
    if any(r["physical_changes"] for r in sensitivity if r["method"] == "ratio/agree"):
        raise ValueError("reference changed under presentation controls")
    faults = fault_matrix(observations, samples)
    for name, data in (
        ("matches", pairs), ("comparisons", comparisons), ("shortcuts", accuracy(observations)),
        ("presentations", sensitivity), ("cues", cues), ("type_order", type_order_check(observations)),
        ("tie_sensitivity", tie_sensitivity(comparisons)), ("grading_controls", faults),
    ):
        write_new(reports / f"{name}.csv", csv_bytes(data))
    write_new(reports / "mock_screens.json", json_bytes(simulated_screens(observations), pretty=True))
    primary_flags = [f for f in flags if f["presentation"] == "baseline"]
    findings.update({
        "margins": gaps,
        "baseline_nuisance_flags": [r for r in primary_flags if not r["feature"].startswith("magnitude")],
        "baseline_magnitude_flags": [r for r in primary_flags if r["feature"].startswith("magnitude")],
        "controlled_order_flags": [r for r in flags if r["presentation"] != "baseline"],
        "source": "synthetic deterministic checks only, no inference",
        "manual_review": "independent review pending",
    })
    write_new(reports / "findings.json", json_bytes(findings, pretty=True))
    hashes = {p.relative_to(root).as_posix(): digest(p) for p in root.rglob("*") if p.is_file()}
    manifest = root / "manifest.json"
    write_new(manifest, json_bytes({
        "design": DESIGN, "proposals": draws, "prior_sites": len(old), "sites": len(sites),
        "requests_per_endpoint": len(seen) // 2, "sha256": hashes,
    }, pretty=True))
    fingerprint = digest(manifest)
    print(f"Verified {len(sites)} sites, {len(pairs)} matched pairs and {len(seen)} unique requests.")
    for name, gate in findings["discrimination"].items():
        status = "passes" if gate["passes"] else "below criterion"
        print(f"{name}  {gate['reduction_pp']:+.3f} pp, {gate['positive_seeds']}/5 positive, {status}")
    print("Review the cue flags, cost assumptions and blinded packet before any inference.")
    print("Phase 2B manifest SHA-256", fingerprint)
    return fingerprint
