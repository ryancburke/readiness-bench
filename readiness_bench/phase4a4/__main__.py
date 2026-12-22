"""Reproduce the offline development package. A successful build still stops for review."""

import argparse
import json
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..phase4a3.panel import resolve
from . import PLAN, PROOF, REPO, ROOT, VERSION, frozen, require, sha
from . import audit, panel, rehearsal, review

RECEIPTS = ("design", "budget", "rehearsal", "manifest", "decision")


def package():
    pins = frozen()
    rows = panel.build()
    checks = audit.design(rows)
    budget = audit.budget(rows)
    simulation = rehearsal.rehearse(rows)
    files = {"prompts.jsonl": jsonl(m for m, k in rows), "private/key.jsonl": jsonl(k for m, k in rows),
             **review.packet(rows)}
    independent = json.loads((PROOF/"independent.json").read_bytes())
    require(independent["public_sha256"] == sha(files["prompts.jsonl"])
            and independent["keys_sha256"] == sha(files["private/key.jsonl"])
            and independent["model_calls"] == 0 and independent["checked"] == len(rows),
            "independent replay does not cover this package")
    for name, result in (("design", checks), ("budget", budget), ("rehearsal", simulation)):
        files[name+".json"] = json_bytes(result, pretty=True)
    source = [*ROOT.glob("*.py"), REPO/"tests"/"phase4a4_independent.py"]
    manifest = dict(version=VERSION, design=PLAN, pinned=pins,
                    source={p.relative_to(REPO).as_posix(): sha(p.read_bytes()) for p in source},
                    evidence={n: sha((PROOF/n).read_bytes()) for n in ("counts.json", "independent.json")},
                    files={name: sha(raw) for name, raw in files.items()})
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    decision = dict(version=VERSION, decision=PLAN["stop"], model_calls=0, generation_budget=0,
                    inference_authorized=False, confirmation_generated=False, human_review="pending",
                    business_recommendation="withheld", prior_preserved=PLAN["predecessor"],
                    total=len(rows), core=checks["core"], scored_mechanisms=checks["mechanism"],
                    other=len(rows)-checks["core"]-checks["mechanism"], reused_factories=48, reused_portfolios=48,
                    independently_replayed=independent["checked"], illustrated_pairs=len(review.EXAMPLES),
                    blind_forms=len([name for name in files if name.startswith("blind/")]),
                    common_controls=checks["common"], mock_joint=simulation["joint"]["status"],
                    mock_joint_counts=simulation["joint"]["tally"], mock_detail=simulation["detail"]["counts"],
                    manifest_sha256=sha(files["manifest.json"]))
    files["decision.json"] = json_bytes(decision, pretty=True)
    return files, decision


def assess(root: Path, create=False):
    require(not root.is_symlink() and (not root.exists() if create else root.is_dir()),
            "create needs a fresh path, verify needs an existing real directory")
    files, decision = package()
    for name in RECEIPTS:
        filename = name+".json"
        require((PROOF/filename).read_bytes() == files[filename], "archived receipt drift "+name)
    if create:
        root.mkdir(parents=True, mode=0o700)
        for directory in ("private", "blind"):
            (root/directory).mkdir(mode=0o700)
        for name, content in files.items():
            write_new(root/name, content)
    for folder in (root, root/"private", root/"blind"):
        require(folder.is_dir() and not folder.is_symlink(), "invalid run folder")
        actual = {p.name for p in folder.iterdir() if p.name != ".DS_Store"}
        expected = {Path(name).name for name in files if (root/name).parent == folder}
        require(actual == expected.union({"private", "blind"} if folder == root else set()), "unexpected or absent file")
    for name, content in files.items():
        dest = root/name
        require(not dest.is_symlink() and dest.is_file() and dest.read_bytes() == content, "run drift "+name)
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("create", "verify", "resolve"):
        sub.add_parser(command).add_argument("path", type=Path)
    args = parser.parse_args()
    if args.command == "resolve":
        result = resolve(args.path.read_text(encoding="utf-8").removesuffix("\n"))[3]
    else:
        result = assess(args.path, args.command == "create")
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
