"""Create or verify an offline diagnostic package. This command has no generation mode."""

import argparse
import json
from pathlib import Path

from ..artifacts import json_bytes, write_new
from . import BASE, LOCK, LOCK_COMMIT, MODELS, PLAN, PROOF, REPO, ROOT, require, sha
from .audit import audit, budget
from .contrasts import gate
from .inspector import page
from .panel import PRIVATE, PUBLIC, original, schedule, streams
from .readers import packet
from .rehearsal import rehearse

RECEIPTS = ("design.json", "budget.json", "rehearsal.json", "manifest.json", "decision.json")


def package():
    base = original()
    pairs = schedule(base)
    design = audit(base, pairs)
    tokens = budget(pairs)
    files = {**streams(pairs), **packet()}
    independent = json.loads((PROOF/"independent.json").read_bytes())
    require(independent["files"] == {p: sha(v) for p, v in files.items()}
            and independent["checked"] == PLAN["extra_per_model"] and independent["blind"] == 64
            and independent["model_calls"] == independent["human_responses"] == 0,
            "visible-text evidence changed")
    controls = json.loads((PROOF/"challenges.json").read_bytes())
    require(controls["public_sha256"] == sha(files[PUBLIC]) and controls["key_sha256"] == sha(files[PRIVATE])
            and controls["model_calls"] == 0 and controls["pairs"] == 312
            and controls["pair_presentations"] == 1248
            and gate(controls["blocks"])["problems"] == controls["decision"]["primary_problems"],
            "stale shortcut evidence")
    files["private/inspect.html"] = page(base, pairs)
    for name, result in (("design", design), ("budget", tokens), ("rehearsal", rehearse(base, pairs))):
        files[name + ".json"] = json_bytes(result, pretty=True)
    evidence = ["independent.json", "challenges.json", *[f"tokens-{m}.json" for m in MODELS]]
    sources = [*ROOT.glob("*.py"), ROOT/"design.json", ROOT/"inspect.html", LOCK,
               REPO/"tests/phase4c1a_independent.py", REPO/"tests/phase4c1a_challenges.py",
               REPO/"readiness_bench/phase4c1/measure.py"]
    manifest = dict(version=PLAN["version"], lock=LOCK_COMMIT, parent=PLAN["parent"], pins=PLAN["pins"],
                    models=BASE["models"], files={k: sha(v) for k, v in files.items()},
                    evidence={f: sha((PROOF/f).read_bytes()) for f in evidence},
                    sources={p.relative_to(REPO).as_posix(): sha(p.read_bytes()) for p in sources})
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    decision = dict(version=PLAN["version"], control_checks=controls["decision"], model_calls=0,
                    status="hold_for_independent_review", inference_authorized=False, generation_budget=0,
                    roles={name: BASE["models"][name]["role"] for name in MODELS},
                    previous_pair="failed_hold", capability_order=None, confirmation=False,
                    original_per_model=len(base), supplement_per_model=len(pairs),
                    original_slots=len(base)*len(MODELS), additional_slots=len(pairs)*len(MODELS),
                    planned_if_both_approved=(len(base)+len(pairs))*len(MODELS),
                    max_supplement_input=tokens["max_input"], tokenizer_only=True, live_feasibility="pending",
                    human_review="pending", human_returns=0, amended_units=24, new_units=0,
                    blind_items=64, manifest_sha256=sha(files["manifest.json"]))
    files["decision.json"] = json_bytes(decision, pretty=True)
    return files, decision


def verify_files(root, files):
    for directory in ("", "public", "private", "blind"):
        path = root / directory
        require(not path.is_symlink() and path.is_dir(), "expected directory " + directory)
        expected = {Path(p).name for p in files if Path(p).parent == Path(directory)}
        if not directory:
            expected.update(["public", "private", "blind"])
        require({p.name for p in path.iterdir()} == expected, "extra or missing files")
    for p, data in files.items():
        path = root / p
        require(not path.is_symlink() and path.is_file() and path.read_bytes() == data,
                "changed file " + p)


def assess(root: Path, create=False):
    require(not root.is_symlink() and (not root.exists() if create else root.is_dir()),
            "create needs a fresh directory, verify needs an existing directory")
    files, decision = package()
    for name in RECEIPTS:
        require(files[name] == (PROOF/name).read_bytes(), "changed receipt " + name)
    if create:
        root.mkdir(parents=True, mode=0o700)
        for directory in ("public", "private", "blind"):
            (root/directory).mkdir(mode=0o700)
        for name, data in files.items():
            write_new(root/name, data)
    verify_files(root, files)
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["create", "verify"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json_bytes(assess(args.folder, args.command == "create"), pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
