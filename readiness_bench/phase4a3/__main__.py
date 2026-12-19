"""Build or reproduce an exposed, offline design. There is deliberately no collection command."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from . import PLAN, PROOF, ROOT, VERSION, require, sha
from . import audit, panel, rehearsal, review

RECEIPTS = ("design","budget","rehearsal","manifest","decision")


def package():
    rows = panel.build()
    summary = audit.design(rows)
    reports = {"design":summary, "budget":audit.budget(rows), "rehearsal":rehearsal.rehearse(rows)}
    files = {"prompts.jsonl":jsonl(m for m,k in rows), "private/key.jsonl":jsonl(k for m,k in rows),
             **review.inspection(rows), **review.blind(rows)}
    for name,obj in reports.items():
        files[name+".json"]=json_bytes(obj,pretty=True)
    manifest = dict(version=VERSION, design=PLAN,
                    input_sha256={f:sha((ROOT/f).read_bytes()) for f in ("design.json","assumptions.json")},
                    counts_sha256=sha((PROOF/"counts.json").read_bytes()),
                    files={name:sha(content) for name,content in files.items()})
    files["manifest.json"]=json_bytes(manifest,pretty=True)
    decision = dict(version=VERSION, decision=PLAN["stop"], model_calls=0, generation_budget=0,
                    inference_authorized=False, confirmation_generated=False, human_review="pending",
                    business_decision="withheld", prior_preserved=PLAN["predecessor"]["commit"],
                    total=summary["total"], matched=summary["matched"], diagnostic=summary["total"]-summary["matched"],
                    factories=48, portfolios=48, illustrated_pairs=len(review.PAIRS), blind_forms=14,
                    perfect_mock=reports["rehearsal"]["flawless"]["status"], manifest_sha256=sha(files["manifest.json"]))
    files["decision.json"]=json_bytes(decision,pretty=True)
    return files,decision


def assess(root: Path, create=False):
    if create:
        require(not root.exists() and not root.is_symlink(),"use a new output directory")
    else:
        require(root.is_dir() and not root.is_symlink(),"expected original directory")
    files,decision = package()
    for name in RECEIPTS:
        filename=name+".json"
        require((PROOF/filename).read_bytes()==files[filename], "archived receipt drift "+name)
    if create:
        root.mkdir(parents=True,mode=0o700)
        for directory in ("private","blind"):
            (root/directory).mkdir(mode=0o700)
        for name,content in files.items():
            write_new(root/name,content)
    for folder in (root,root/"private",root/"blind"):
        require(folder.is_dir() and not folder.is_symlink(), "invalid run folder")
        actual={p.name for p in folder.iterdir() if p.name!=".DS_Store"}
        expected={Path(name).name for name in files if (root/name).parent==folder}
        require(actual==expected.union({"private","blind"} if folder==root else set()),"unexpected or absent file")
    for name,content in files.items():
        dest=root/name
        require(not dest.is_symlink() and dest.is_file() and dest.read_bytes()==content, "run drift "+name)
    return decision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("create","verify","resolve"):
        sub.add_parser(command).add_argument("path",type=Path)
    args = parser.parse_args()
    if args.command=="resolve":
        result = panel.resolve(args.path.read_text(encoding="utf-8").removesuffix("\n"))[3]
    else:
        result = assess(args.path, args.command=="create")
    print(json_bytes(result,pretty=True).decode(), end="")


if __name__=="__main__":
    main()
