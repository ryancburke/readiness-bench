"""Gemma on the frozen Phase 3B checks and Phase 3D panel. Only run performs inference."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.panel import interface
from ..experiment.pilot import sha
from ..phase3d.panel import PUBLIC, public as panel
from .dispatch import BLOCKS, public, run
from .runtime import worker


def stage(root: Path, folder: Path) -> dict:
    calls = panel(root)
    folder.mkdir(parents=True, exist_ok=False)
    write_new(folder / PUBLIC, jsonl(calls))
    write_new(folder / "interface.jsonl", jsonl(interface()))
    return {k: sha(json_bytes(public(folder, k))) for k in BLOCKS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("stage", "run", "score", "audit", "compare"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name not in ("stage", "compare"):
            sub.add_argument("block", choices=BLOCKS)
        sub.add_argument("folder", type=Path)
        if name == "run":
            sub.add_argument("--assets", required=True, type=Path)
            sub.add_argument("--weights", required=True, type=Path)
            sub.add_argument("--budget", type=int, required=True)
        if name == "score":
            sub.add_argument("--export", type=Path)
        if name == "compare":
            sub.add_argument("--baselines", required=True, type=Path)
            sub.add_argument("--controls", required=True, type=Path)
    args = parser.parse_args()
    if args.command == "stage":
        result = stage(args.root, args.folder)
    elif args.command == "run":
        if args.folder.exists() or args.budget != BLOCKS[args.block]:
            parser.error("requires a fresh ledger and the exact block budget")
        public(args.root, args.block)
        with worker(args.assets, args.weights) as (engine, identity):
            run(args.root, args.block, args.folder, engine, identity, args.budget)
        result = dict(recorded=args.budget, block=args.block)
    else:
        from .archive import audit, compare_archives, record
        if args.command == "score":
            result = record(args.root, args.block, args.folder, args.export)
        elif args.command == "audit":
            result, _ = audit(args.root, args.block, args.folder)
        else:
            result = compare_archives(args.root, args.folder, args.baselines, args.controls)
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
