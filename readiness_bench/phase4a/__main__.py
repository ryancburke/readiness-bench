"""Offline Phase 4A development instrument. No generation or model interface."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from . import budget, inspect, review
from .evaluate import fractions, sql
from .panel import verify
from .reader import read


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "budget", "worksheets", "review", "inspect"):
        sub = commands.add_parser(name)
        sub.add_argument("root", type=Path)
        if name in ("worksheets", "inspect"):
            sub.add_argument("destination", type=Path)
        if name == "review":
            sub.add_argument("responses", type=Path, nargs="+")
        if name == "budget":
            sub.add_argument("--receipt", type=Path, default=budget.EVIDENCE / "receipts.json")
    commands.add_parser("resolve", help="check a single prompt text file").add_argument("text", type=Path)
    args = parser.parse_args()
    if args.command in ("create", "verify"):
        result = verify(args.root, create=args.command == "create")
    elif args.command == "budget":
        result = budget.report(args.root, args.receipt)
    elif args.command == "inspect":
        result = inspect.assemble(args.root, args.destination)
    elif args.command == "worksheets":
        result = review.generate(args.root, args.destination)
    elif args.command == "review":
        result = review.evaluate(args.root, args.responses)
    else:
        case = read(args.text.read_text(encoding="utf-8").removesuffix("\n"))
        decision = fractions(case.facts, case.lower)
        if sql(case.facts, case.lower) != decision:
            raise ValueError("the two references disagree")
        result = dict(answer=decision.answer, worlds=[w._asdict() for w in decision.worlds])
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
