"""Command-line entry point for the offline pilot."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .artifacts import generate, json_bytes, verify, write_new
from .generation import DESIGN
from .prompts import CONDITIONS
from .responses import MOCKS, replay
from .scoring import score


def check_run(directory: Path) -> None:
    answers = verify(directory)
    cells = defaultdict(set)
    for k in answers.values():
        cells[k.site].add((k.layout, k.supplied, k.guided))
    if len(answers) != 240 or len(cells) != 30 or any(c != set(CONDITIONS) for c in cells.values()):
        raise ValueError("expected 30 sites with all eight unique conditions per site")
    if Counter(k.stratum for k in answers.values()) != {"reversal": 160, "stable": 80}:
        raise ValueError("unexpected reversal/stable mix")
    manifest = json.loads((directory / "manifest.json").read_bytes())
    print(f"{directory} ({manifest['split']}, seed {manifest['seed']})")
    print("Verified 30 sites, 8 conditions each, 240 unique IDs and byte-identical regeneration.")
    print("Prompt file SHA-256", manifest["sha256"]["prompts.jsonl"])


def show_summary(report: dict) -> None:
    for side in ("first", "second"):
        if side not in report:
            continue
        result = report[side]
        counts = result["counts"]["all"]
        print(f"{result['source']}  {counts['correct']}/{counts['scheduled']} correct, "
              f"{counts['missing']} missing, {counts['failed']} failed, {counts['invalid']} invalid")
        for group in ("all", "reversal", "stable"):
            contrast = result["paired"][group]["guidance_supplied"]
            print(f"  {group}  supplied-policy guidance gain "
                  f"{contrast['all_scheduled']['gain_pp']:+.3f} pp, "
                  f"{contrast['incomplete_pairs']}/{contrast['scheduled_pairs']} pairs incomplete")
    if "second" in report:
        comparison = report["guidance_supplied_first_minus_second"]["all"]
        print(f"First minus second gain {comparison['all_scheduled']['difference_pp']:+.3f} pp, "
              f"{comparison['incomplete_pairs']} pairs incomplete across files")


def reproduce(directory: Path) -> None:
    generate(directory)
    check_run(directory)
    print("MOCK verification only. No inference.")
    for mode in MOCKS:
        path = directory / f"MOCK-{mode}.jsonl"
        replay(directory, path, mock=mode)
        report = score(directory, path)
        counts = report["first"]["counts"]["all"]
        target = 240 if mode == "oracle" else 80
        if counts["correct"] != target or counts["completed"] != 240 or counts["invalid"]:
            raise ValueError(f"unexpected MOCK/{mode} result")
        write_new(directory / f"MOCK-{mode}.score.json", json_bytes(report, pretty=True))
        show_summary(report)


def main() -> None:
    parser = argparse.ArgumentParser(description="Readiness Bench offline pilot. No inference.")
    commands = parser.add_subparsers(dest="command", required=True)

    full = commands.add_parser("reproduce", help="generate and verify all three MOCK controls")
    full.add_argument("directory", type=Path, nargs="?", default=Path("runs/phase1"))

    create = commands.add_parser("generate", help="create a fresh experiment directory")
    create.add_argument("directory", type=Path)
    design = create.add_mutually_exclusive_group()
    design.add_argument("--split", choices=tuple(DESIGN["seeds"]), default="pilot")
    design.add_argument("--seed", type=int, help="use a custom integer seed")

    check = commands.add_parser("verify", help="check files against exact regeneration")
    check.add_argument("directory", type=Path)

    play = commands.add_parser("replay", help="align a recording or emit labeled MOCK responses")
    play.add_argument("directory", type=Path)
    source = play.add_mutually_exclusive_group(required=True)
    source.add_argument("--mock", choices=MOCKS)
    source.add_argument("--recorded", type=Path, help="recorded response JSONL")
    play.add_argument("--out", type=Path, required=True)

    evaluate = commands.add_parser("score", help="score one or compare two response files")
    evaluate.add_argument("directory", type=Path)
    evaluate.add_argument("responses", type=Path)
    evaluate.add_argument("--compare", type=Path, help="second recording for first minus second gain")
    evaluate.add_argument("--out", type=Path, help="new report file, defaults to JSON on stdout")

    args = parser.parse_args()
    try:
        if args.command == "reproduce":
            reproduce(args.directory)
        elif args.command in ("generate", "verify"):
            if args.command == "generate":
                generate(args.directory, args.split, args.seed)
            check_run(args.directory)
        elif args.command == "replay":
            result = replay(args.directory, args.out, mock=args.mock, recorded=args.recorded)
            print(f"{result.source}  {len(result.records)} response records written to {args.out}")
        elif args.command == "score":
            report = score(args.directory, args.responses, args.compare)
            data = json_bytes(report, pretty=True)
            if args.out:
                write_new(args.out, data)
                show_summary(report)
            else:
                sys.stdout.buffer.write(data)
    except FileExistsError as exc:
        parser.error(f"refusing to overwrite {exc.filename}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
