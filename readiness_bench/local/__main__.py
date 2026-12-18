"""CLI for the independent, local-only Phase 3A experiment."""

import argparse
import sqlite3
from pathlib import Path

from ..artifacts import json_bytes, write_new
from ..experiment.pilot import sha
from .schedule import design, dry_run, schedule
from .trial import INPUT_SHA, _check_input, execute, replay


def main():
    parser = argparse.ArgumentParser(description="Phase 3A • fixed minimal panel only")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("plan", "check", "run", "replay", "score"):
        sub = commands.add_parser(name)
        sub.add_argument("pilot", type=Path)
        if name in ("run", "replay", "score"):
            sub.add_argument("directory", type=Path)
        if name in ("check", "run"):
            sub.add_argument("--assets", required=True, type=Path)
        if name == "run":
            sub.add_argument("--budget", type=int, required=True, choices=[design()["budget"]])
            sub.add_argument("--resume", action="store_true")
        if name != "run":
            sub.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "plan":
            result = dry_run(args.pilot)
        elif args.command in ("check", "run"):
            from .process import worker
            spec, calls = design(), schedule(args.pilot)
            with worker(args.assets) as (engine, identity):
                if args.command == "check":
                    items = [engine.tokenize(c["prompt"]) for c in calls]
                    for item, call in zip(items, calls, strict=True):
                        _check_input(item, call["prompt"], spec)
                    lengths = [x["input_tokens"] for x in items]
                    if sha(json_bytes(items)) != INPUT_SHA:
                        raise ValueError("unexpected rendered inputs")
                    result = {"mode": "tokenization only", "identity": identity,
                              "input_sha256": sha(json_bytes(items)), "n": len(lengths),
                              "min": min(lengths), "max": max(lengths), "total": sum(lengths)}
                else:
                    result = execute(args.pilot, args.directory, engine, identity, resume=args.resume)
        else:
            result, rows = replay(args.pilot, args.directory)
            if args.command == "replay":
                result["records"] = rows
            else:
                from .report import measures
                result["analysis"] = measures(args.pilot, rows)
        data = json_bytes(result, pretty=True)
        if getattr(args, "out", None):
            write_new(args.out, data)
            print(f"Wrote {args.out}")
        else:
            print(data.decode(), end="")
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Inspect the ledger with replay before resuming.\n")


if __name__ == "__main__":
    main()
