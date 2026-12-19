"""Build and check the offline design. There is deliberately no inference command."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from . import PLAN, PROOF, VERSION, require
from . import analysis, audit, closure, decision, panel, review
from .services import resolve


def match(name: str, report: dict) -> str:
    raw = json_bytes(report, pretty=True)
    require(raw == (PROOF/f"{name}.json").read_bytes(), f"receipt mismatch for {name}")
    return sha(raw)


def assess(root: Path, create=False):
    if create:
        root.mkdir(exist_ok=False, parents=True)
    rows, manifest = panel.materialize(root/"panel", create=create)
    evidence = {"manifest": match("manifest", manifest)}
    for name, run in (("audit", audit.design), ("budget", audit.budget), ("mock", analysis.rehearse),
                      ("planning", decision.planning)):
        evidence[name] = match(name, run(rows))
    with TemporaryDirectory() as work:
        out = root if create else Path(work)
        evidence["inspection"] = match("inspection", review.inspect(rows, out/"inspect.html"))
        forms = review.worksheets(out/"blind")
        evidence["forms"] = match("forms", forms)
        if not create:
            for path in [out/"inspect.html", *(out/"blind").iterdir()]:
                dest = root/path.relative_to(out)
                require(not dest.is_symlink() and dest.read_bytes() == path.read_bytes(), "review file drift")
    return dict(decision="stop_for_design_review", version=VERSION, predecessor="closed_development_only",
                inference_authorized=False, split=PLAN["split"], generation_budget=0, model_calls=0,
                business_thresholds="proposal_only", confirmation_generated=False, human_review="pending",
                matched_actions=manifest["families"]["matched"], total_prompts=manifest["prompts"],
                readers_per_rotation=PLAN["readers_per_form"], blind_forms=forms["forms"], evidence_sha256=evidence)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "predecessor", "resolve"):
        sub.add_parser(name).add_argument("path", type=Path)
    sub.add_parser("review").add_argument("returns", type=Path, nargs="*")
    args = parser.parse_args()
    if args.command == "review":
        result = review.review(args.returns)
    elif args.command == "resolve":
        result = resolve(args.path.read_text(encoding="utf-8").removesuffix("\n"))
    elif args.command == "predecessor":
        result = closure.regression(args.path)
        match("closure", result)
    else:
        result = assess(args.path, args.command == "create")
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
