"""Phase 3F. History, worksheets, offline replay and isolated local runs."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from .design import BUDGET, MODELS
from .panel import public, verify_panel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("history", "deferral", "worksheets", "check-sheet", "create", "verify",
                 "preflight", "run", "score", "audit", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name in ("history", "deferral"):
            sub.add_argument("--docs", type=Path, default=Path("docs"))
        if name not in ("preflight", "run", "score", "audit", "compare"):
            continue
        if name != "compare":
            sub.add_argument("model", choices=MODELS)
        if name != "preflight":
            sub.add_argument("folder", type=Path)
        if name in ("run", "preflight"):
            sub.add_argument("--assets", required=True, type=Path)
            sub.add_argument("--weights", type=Path)
        if name == "run":
            sub.add_argument("--budget", type=int, required=True, choices=[BUDGET])
        if name == "score":
            sub.add_argument("--export", type=Path)
    args = parser.parse_args()
    if args.command in ("create", "verify"):
        result = verify_panel(args.root, create=args.command == "create")
    elif args.command in ("history", "deferral"):
        from .history import history
        result = history(args.root, args.docs, binary=args.command == "deferral")
    elif args.command in ("worksheets", "check-sheet"):
        from .review import generate, score_sheet
        result = generate(args.root) if args.command == "worksheets" else score_sheet(args.root)
    elif args.command in ("run", "preflight"):
        from .dispatch import preflight, run, worker
        if args.command == "run" and args.folder.exists():
            parser.error("requires a fresh ledger")
        if (args.weights is None) != (args.model == "4b"):
            parser.error("supply --weights only for 14b or gemma")
        calls = public(args.root)
        with worker(args.model, args.assets, args.weights) as (engine, identity):
            if args.command == "preflight":
                manifest = preflight(calls, args.model, engine, identity)
                lengths = [x["input_tokens"] for x in manifest["inputs"]]
                result = dict(encoded=len(lengths), generated=0, model=args.model,
                              min_tokens=min(lengths), max_tokens=max(lengths),
                              worker_sha256=sha(json_bytes(identity)),
                              inputs_sha256=sha(json_bytes(manifest["inputs"])))
            else:
                run(args.root, args.model, args.folder, engine, identity, args.budget)
                result = dict(recorded=BUDGET, model=args.model)
    else:
        from .archive import audit, compare_archives, record
        if args.command == "score":
            result = record(args.root, args.model, args.folder, args.export)
        elif args.command == "audit":
            result, _ = audit(args.root, args.model, args.folder)
        else:
            result = compare_archives(args.root, args.folder)
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
