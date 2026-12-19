"""Phase 4A.1 local development and review only. No inference command."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from ..phase4a.panel import load_panel
from . import budget, inspect, review, scoring
from .diagnostics import prior
from .panel import PROOF, load, verify
from .reference import resolve
from .surface import screen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "predecessor", "screen", "budget", "score", "worksheets", "review", "inspect"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name in ("worksheets", "inspect"):
            sub.add_argument("destination", type=Path)
        if name == "score":
            sub.add_argument("records", type=Path)
        if name == "review":
            sub.add_argument("returns", type=Path, nargs="+")
        if name == "budget":
            sub.add_argument("--receipt", type=Path, default=PROOF/"receipts.json")
    commands.add_parser("resolve").add_argument("text", type=Path)
    args = parser.parse_args()
    if args.command in ("create", "verify"):
        result = verify(args.root, create=args.command == "create")
    elif args.command == "predecessor":
        result = prior(load_panel(args.root))
    elif args.command == "screen":
        result = screen(load(args.root)[0])
    elif args.command == "budget":
        result = budget.report(args.root, args.receipt)
    elif args.command == "score":
        result = scoring.report(args.root, args.records)
    elif args.command == "inspect":
        result = inspect.assemble(args.root, args.destination)
    elif args.command == "worksheets":
        result = review.worksheets(args.root, args.destination)
    elif args.command == "review":
        result = review.review(args.root, args.returns)
    else:
        result = resolve(args.text.read_text(encoding="utf-8").removesuffix("\n"))
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
