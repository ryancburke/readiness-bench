"""Phase 3D. Only run performs inference. Other commands work without weights."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from .design import BUDGET, MODELS
from .panel import verify_panel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "run", "score", "audit", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name in ("create", "verify"):
            continue
        if name != "compare":
            sub.add_argument("model", choices=MODELS)
        sub.add_argument("folder", type=Path)
        if name == "run":
            sub.add_argument("--assets", required=True, type=Path)
            sub.add_argument("--weights", type=Path)
            sub.add_argument("--budget", type=int, required=True, choices=[BUDGET])
        if name == "score":
            sub.add_argument("--export", type=Path)
    args = parser.parse_args()
    if args.command in ("create", "verify"):
        result = verify_panel(args.root, create=args.command == "create")
    elif args.command == "run":
        from ..comparison.runtime import worker
        from .dispatch import run
        if args.folder.exists() or (args.weights is not None) != (args.model == "14b"):
            parser.error("requires a fresh ledger and --weights only for 14b")
        with worker(args.model, args.assets, args.weights) as (engine, identity):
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
