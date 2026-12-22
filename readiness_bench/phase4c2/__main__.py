"""Phase 4C.2 offline review. The only possible responses are deterministic test fixtures."""

import argparse
import json
from pathlib import Path

from ..artifacts import json_bytes, write_new
from . import COMMIT, LOCK, PLAN, PROOF, REPO, ROOT, TOTAL, require, sha
from .freeze import PUBLIC, SLOTS, build
from .ledger import FAULTS, record, replay
from .readers import coverage
from .rehearsal import run

RECEIPTS = ("design.json","readers.json","rehearsal.json","manifest.json","decision.json")


def material():
    files = build()
    files["readers.json"] = json_bytes(coverage(files), pretty=True)
    files["rehearsal.json"] = json_bytes(run(files), pretty=True)
    return files


def package():
    files = material()
    check = (PROOF/"independent.json").read_bytes()
    independent = json.loads(check)
    hashes = {p: sha(v) for p,v in files.items()}
    require(independent["files"] == hashes and independent["slots"] == TOTAL
            and independent["model_calls"] == independent["human_responses"] == 0, "stale external check")
    sources = [*ROOT.glob("*.py"), ROOT/"design.json", ROOT/"ids.txt", LOCK,
               REPO/"tests/phase4c2_independent.py"]
    manifest = dict(version=PLAN["version"], parent=PLAN["parent"], freeze=COMMIT, files=hashes,
                    independent_sha256=sha(check), pins=PLAN["pins"],
                    sources={p.relative_to(REPO).as_posix(): sha(p.read_bytes()) for p in sources})
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    prior = json.loads((REPO/"docs/phase4c1a-evidence/decision.json").read_bytes())
    decision = dict(version=PLAN["version"], freeze=COMMIT, **PLAN["gate"], status="hold_before_preflight",
                    planned_slots=TOTAL, preflight_slots_in_benchmark=0, model_calls=0, human_returns=0,
                    inherited_flags=prior["control_checks"]["problems"], capability_order=None,
                    units_per_task=PLAN["units_per_task"], historical_baseline=PLAN["baseline"],
                    manifest_sha256=sha(files["manifest.json"]))
    files["decision.json"] = json_bytes(decision, pretty=True)
    return files


def install(root, files):
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, data in files.items():
        path = root/name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        write_new(path, data)


def compare(root, files):
    require(root.is_dir() and not root.is_symlink(), "invalid package path")
    expected = {Path(p) for p in files}
    directories = {d for p in expected for d in p.parents if d != Path(".")}
    actual = {p.relative_to(root) for p in root.rglob("*")}
    require(actual == expected | directories, "extra or missing entries")
    for p in actual:
        path = root/p
        require(not path.is_symlink() and (path.is_dir() if p in directories else
                path.is_file() and path.read_bytes() == files[str(p)]), f"package drift at {p}")


def assess(root: Path, create=False):
    require(not root.is_symlink() and (not root.exists() if create else root.is_dir()), "invalid destination")
    files = package()
    for name in RECEIPTS:
        require(files[name] == (PROOF/name).read_bytes(), "changed receipt " + name)
    if create:
        install(root, files)
    compare(root, files)
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "readers", "rehearse", "audit"):
        cmd = sub.add_parser(name, allow_abbrev=False)
        cmd.add_argument("folder", type=Path)
        if name == "readers":
            cmd.add_argument("returns", type=Path)
        elif name in ("rehearse", "audit"):
            cmd.add_argument("journal", type=Path)
            cmd.add_argument("--scenario", choices=FAULTS, default="complete")
    args = parser.parse_args()
    files = assess(args.folder, args.command == "create")
    if args.command == "readers":
        result = coverage(files, args.returns)
    elif args.command in ("rehearse", "audit"):
        path = args.journal
        require(not path.is_symlink() and not path.resolve().is_relative_to(args.folder.resolve()),
                "keep the journal outside the package")
        if args.command == "rehearse":
            record(path, files[PUBLIC], files[SLOTS], args.scenario)
        require(path.is_file(), "missing journal")
        result, _ = replay(path.read_bytes(), files[PUBLIC], files[SLOTS], args.scenario)
    else:
        result = json.loads(files["decision.json"])
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
