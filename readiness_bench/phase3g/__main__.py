"""Phase 3G. Offline panel, isolated Qwen 14B diagnostic and archival checks."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from .panel import BUDGET, MODEL, public, verify_panel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "run", "score", "audit", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name in ("create", "verify"):
            continue
        sub.add_argument("folder", type=Path)
        if name == "run":
            sub.add_argument("--assets", required=True, type=Path)
            sub.add_argument("--weights", required=True, type=Path)
            sub.add_argument("--budget", type=int, required=True, choices=[BUDGET])
        if name == "score":
            sub.add_argument("--export", type=Path)
        if name == "compare":
            sub.add_argument("--prior", type=Path, required=True)
    args = parser.parse_args()
    if args.command in ("create", "verify"):
        result = verify_panel(args.root, create=args.command == "create")
    elif args.command == "run":
        from ..comparison.runtime import worker
        from .dispatch import run
        if args.folder.exists():
            parser.error("requires a fresh ledger")
        public(args.root)
        with worker(MODEL, args.assets, args.weights) as (engine, identity):
            run(args.root, args.folder, engine, identity, args.budget)
            result = dict(recorded=BUDGET, model=MODEL)
    else:
        from .archive import audit, record, repeat_check
        if args.command == "score":
            result = record(args.root, args.folder, args.export)
        elif args.command == "audit":
            result, _ = audit(args.root, args.folder)
        else:
            result = repeat_check(args.root, args.folder, args.prior)
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
