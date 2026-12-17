"""Reproduce the measurement audit or grade offline recordings."""

import argparse
import subprocess
from pathlib import Path

from ..artifacts import json_bytes, write_new
from .grading import score
from .runner import reproduce, verify

PIN = Path(__file__).with_name("phase2b-v1.sha256")


def main():
    parser = argparse.ArgumentParser(description="Phase 2B validation. Offline, no inference.")
    commands = parser.add_subparsers(dest="command", required=True)
    full = commands.add_parser("reproduce", help="generate and audit all three new arms")
    full.add_argument("directory", nargs="?", type=Path, default=Path("runs/phase2b"))
    full.add_argument("--baseline", type=Path, help="existing verified Phase 2A directory (read-only)")
    check = commands.add_parser("verify", help="verify the frozen manifest and every listed file")
    check.add_argument("directory", type=Path)
    for name in ("score", "review"):
        task = commands.add_parser(name, help=("grade the primary recording" if name == "score"
                                               else "grade the 16-case review sheet"))
        task.add_argument("directory", type=Path)
        task.add_argument("recording", type=Path)
        task.add_argument("--out", type=Path, required=True, help="new report file")
        if name == "score":
            task.add_argument("--endpoint", choices=("exact", "totals"), required=True)
    args = parser.parse_args()
    try:
        if args.command == "reproduce":
            reproduce(args.directory, args.baseline)
        info = verify(args.directory, PIN.read_text(encoding="ascii").strip())
        print(f"Verified the pinned manifest and {len(info['sha256'])} artifacts.")
        if args.command in ("score", "review"):
            review = args.command == "review"
            report = score(args.directory, args.recording, "totals" if review else args.endpoint,
                           review=review)
            write_new(args.out, json_bytes(report, pretty=True))
            print(f"{report['source']}  {report['scheduled']} scheduled, {len(report['issues'])} issues")
            if "correct_action_and_totals" in report:
                print("Correct action and totals", report["correct_action_and_totals"])
            if not review:
                print("Provisional action screen", report["action_screen"]["status"])
    except FileExistsError as exc:
        parser.error(f"refusing to overwrite {exc.filename}")
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
