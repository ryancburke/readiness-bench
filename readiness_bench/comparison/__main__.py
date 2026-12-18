"""Phase 3B. Only the explicit run command generates responses."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from .panel import BLOCKS, create, verify_panel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "check", "run", "score", "audit", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name in ("create", "verify"):
            continue
        if name != "compare":
            sub.add_argument("block", choices=list(BLOCKS))
        if name != "check":
            sub.add_argument("directory", type=Path)
        if name in ("check", "run"):
            sub.add_argument("--assets", required=True, type=Path)
            sub.add_argument("--weights", type=Path)
        if name == "run":
            sub.add_argument("--budget", type=int, required=True)
        if name == "score":
            sub.add_argument("--export", type=Path)
    args = parser.parse_args()
    if args.command == "create":
        result = create(args.root)
    elif args.command == "verify":
        result = verify_panel(args.root)
    elif args.command in ("check", "run"):
        from .dispatch import preflight, run
        from .runtime import worker
        if args.command == "run":
            if args.budget != BLOCKS[args.block] or args.directory.exists():
                parser.error("requires exact frozen budget and an unused directory")
        with worker(args.block, args.assets, args.weights) as (engine, identity):
            if args.command == "check":
                manifest = preflight(args.root, args.block, engine, identity)
                lengths = [x["input_tokens"] for x in manifest["inputs"]]
                result = dict(mode="tokenization only", verified=len(lengths), total=sum(lengths),
                              minimum=min(lengths), maximum=max(lengths))
            else:
                run(args.root, args.block, args.directory, engine, identity)
                result = dict(recorded=args.budget, block=args.block)
    else:
        from .archive import audit, compare_archives, export, report
        from .dispatch import replay
        if args.command == "score":
            data = replay(args.root, args.block, args.directory)
            result = (export(args.root, args.block, args.export, data) if args.export
                      else report(args.root, args.block, *data))
        elif args.command == "audit":
            result, _ = audit(args.root, args.block, args.directory)
        else:
            result = compare_archives(args.root, args.directory)
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
