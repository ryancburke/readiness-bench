"""Phase 4A.1c. Local synthetic instrument and review utilities, no inference."""

import argparse
from pathlib import Path

from ..artifacts import json_bytes
from ..phase4a1 import review as forms
from ..phase4a1.reference import resolve
from . import analysis, guards, review
from .config import PROOF, decode
from .panel import load, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "predecessor", "guards", "budget", "screen", "score",
                 "inspect", "worksheets", "review", "stop"):
        cmd = commands.add_parser(name)
        cmd.add_argument("root", type=Path, help="4A.1c panel")
        if name in ("inspect", "worksheets"):
            cmd.add_argument("destination", type=Path)
        if name == "review":
            cmd.add_argument("returns", type=Path, nargs="+")
        if name == "score":
            cmd.add_argument("records", type=Path)
        if name == "budget":
            cmd.add_argument("--receipt", type=Path, default=PROOF/"receipts.json")
        if name in ("stop", "predecessor"):
            cmd.add_argument("prior", type=Path, help="frozen 4A.1b panel")
        # The earlier two-meter regression also participates in closure.
        if name == "stop":
            cmd.add_argument("v2", type=Path, help="frozen 4A.1 v2 panel")
    commands.add_parser("resolve").add_argument("text", type=Path)
    args = parser.parse_args()
    match args.command:
        case "create" | "verify":
            result = verify(args.root, create=args.command == "create")
        case "predecessor":
            result = guards.predecessor(args.root, args.prior)
        case "guards":
            result = guards.audit(*load(args.root))
        case "budget":
            result = analysis.tokens(args.root, args.receipt)
        case "screen":
            result = analysis.screen(load(args.root)[0])
        case "score":
            result = analysis.score(*load(args.root), args.records.read_bytes())
        case "inspect":
            result = review.assemble(args.root, args.destination)
        case "worksheets":
            result = forms.worksheets(args.root, args.destination, **review.OPTIONS)
        case "review":
            result = forms.review(args.root, args.returns, **review.OPTIONS)
        case "resolve":
            result = resolve(args.text.read_text(encoding="utf-8").removesuffix("\n"), decoder=decode)
        case "stop":
            from .stopping import evaluate
            result = evaluate(args.root, args.prior, args.v2)
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
