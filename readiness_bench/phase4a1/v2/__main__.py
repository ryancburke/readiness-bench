"""Revised Phase 4A.1. Offline development, no inference command."""

import argparse
from pathlib import Path

from ...artifacts import json_bytes
from .. import budget, panel as previous, review as forms, scoring
from ..reference import resolve
from ..surface import screen
from . import guards, review
from .generate import PLAN, ROOT, decode
from .panel import PROOF, load, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("create", "verify", "predecessor", "guards", "budget", "screen", "score",
                 "inspect", "worksheets", "review"):
        cmd = commands.add_parser(name)
        cmd.add_argument("root", type=Path, help="frozen v1 panel" if name == "predecessor" else "v2 panel")
        if name in ("inspect", "worksheets"):
            cmd.add_argument("destination", type=Path)
        if name == "review":
            cmd.add_argument("returns", type=Path, nargs="+")
        if name == "score":
            cmd.add_argument("records", type=Path)
        if name == "budget":
            cmd.add_argument("--receipt", type=Path, default=PROOF/"receipts.json")
    commands.add_parser("resolve").add_argument("text", type=Path)
    args = parser.parse_args()
    match args.command:
        case "create" | "verify":
            result = verify(args.root, create=args.command == "create")
        case "predecessor":
            result = guards.prior(previous.load(args.root)[0])
        case "guards":
            result = guards.audit(*load(args.root))
        case "budget":
            result = budget.report(args.root, args.receipt, pins=ROOT, extras=PLAN["extra_contrasts"])
        case "screen":
            result = screen(load(args.root)[0], decoder=decode, additional=guards.temporal_features)
        case "score":
            panel, links = load(args.root)
            result = scoring.summary([k for _, k in panel], links, args.records.read_bytes(), detail=True)
        case "inspect":
            result = review.assemble(args.root, args.destination)
        case "worksheets":
            result = forms.worksheets(args.root, args.destination, **review.OPTIONS)
        case "review":
            result = forms.review(args.root, args.returns, **review.OPTIONS)
        case "resolve":
            result = resolve(args.text.read_text(encoding="utf-8").removesuffix("\n"), decoder=decode)
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
