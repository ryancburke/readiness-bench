"""Build, verify and inspect the Phase 4C.1 design. No inference path."""

import argparse
import json
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from . import MODELS, PLAN, PROOF, REPO, ROOT, require, sha
from .analysis import rehearse
from .audit import budget, design
from .panel import PRIVATE, PUBLIC, schedule
from .review import inspector, packet

RECEIPTS = ("design.json","budget.json","rehearsal.json","manifest.json","decision.json")


def package():
    pairs = schedule()
    structure, tokens, mock = design(pairs), budget(pairs), rehearse(pairs)
    files = {PUBLIC: jsonl(m for m,k in pairs), PRIVATE: jsonl(k for m,k in pairs),
             "private/inspect.html": inspector(pairs), **packet()}
    independent = json.loads((PROOF / "independent.json").read_bytes())
    require(independent["public_sha256"] == sha(files[PUBLIC]) and
            independent["keys_sha256"] == sha(files[PRIVATE]) and
            sum(independent["checked"].values()) == 816 and independent["blind_questions"] == 48 and
            independent["model_calls"] == 0, "missing independent reference checks")
    for name, result in (("design",structure), ("budget",tokens), ("rehearsal",mock)):
        files[name+".json"] = json_bytes(result, pretty=True)
    sources = [*ROOT.glob("*.py"), ROOT / "design.json", ROOT / "capability.json",
               REPO / "tests/phase4c1_independent.py", REPO / "docs/phase4c1-lock.md",
               REPO / "docs/phase4c1-amendment.md"]
    evidence = ["draw.json","independent.json", *[f"tokens-{m}.json" for m in MODELS]]
    manifest = dict(version=PLAN["version"], layout="1.1", parent=PLAN["parent"],
                    sampling_lock="8da1b13d91becef500336b28e3642ea62fbd1b81",
                    presentation_amendment="ffd2c51e5cb54d42931926b756a7b715140869c3",
                    files={k:sha(data) for k,data in files.items()},
                    source={p.relative_to(REPO).as_posix():sha(p.read_bytes()) for p in sources},
                    evidence={n:sha((PROOF/n).read_bytes()) for n in evidence})
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    decision = dict(version=PLAN["version"], **PLAN["gate"], layout="1.1", model_calls=0,
                    prior_qualification="failed_5_of_8_and_1_of_8_required_7", historical_baseline="4b",
                    roster=list(MODELS), capability_order=None, exposed_units=24, independent_references=816,
                    planned_direct=2688, planned_diagnostics=576, human_forms=4, human_responses=0,
                    tokenizer_counts_only=True, max_input=max(v["max_input"] for v in tokens["models"].values()),
                    live_worker_preflight="pending", substitution="withheld", manifest_sha256=sha(files["manifest.json"]))
    files["decision.json"] = json_bytes(decision, pretty=True)
    return files, decision


def assess(folder: Path, create=False):
    require(not folder.is_symlink() and (not folder.exists() if create else folder.is_dir()),
            "create needs a fresh folder and verify an existing package")
    files, decision = package()
    for name in RECEIPTS:
        require((PROOF / name).read_bytes() == files[name], "receipt mismatch " + name)
    directories = ("public","private","blind")
    if create:
        folder.mkdir(parents=True, mode=0o700)
        for directory in directories:
            (folder/directory).mkdir(mode=0o700)
        for name, content in files.items():
            write_new(folder / name, content)
    for directory in ("", *directories):
        root = folder / directory
        require(root.is_dir() and not root.is_symlink(), "invalid directory")
        expected = {Path(p).name for p in files if (folder/p).parent == root}
        if not directory:
            expected.update(directories)
        require({p.name for p in root.iterdir()} == expected, "extra or missing files")
    for name, content in files.items():
        path = folder / name
        require(not path.is_symlink() and path.is_file() and path.read_bytes() == content,
                "changed package file " + name)
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["create","verify"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json_bytes(assess(args.folder, args.command == "create"), pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
