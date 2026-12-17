"""One offline command family. Generation and scoring are separate from mock dispatch."""

import argparse
import json
import sqlite3
from pathlib import Path

from ..artifacts import json_bytes, write_new
from .analysis import score
from .execution import MOCKS, Config, Model, replay, run
from .leakage import posthoc
from .pilot import PANELS, PIN, create, verify
from .review import packet
from .sampling import generate, historical_audit
from .simulations import simulations


def main():
    parser = argparse.ArgumentParser(description="Phase 2C • development data and MOCK controls only")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("reproduce", "verify"):
        task = commands.add_parser(name, help="build and verify" if name == "reproduce" else "verify read-only")
        task.add_argument("pilot", type=Path, nargs="?", default=Path("runs/phase2c"))
        task.add_argument("--history", type=Path, help="also verify frozen Phase 2B and audit hidden cues")
    review = commands.add_parser("packet", help="write a blinded human worksheet")
    review.add_argument("pilot", type=Path)
    review.add_argument("--out", type=Path, required=True)
    mock = commands.add_parser("run", help="schedule only the requested panel with a local MOCK")
    mock.add_argument("pilot", type=Path)
    mock.add_argument("directory", type=Path)
    mock.add_argument("--mock", choices=MOCKS, required=True)
    mock.add_argument("--budget", type=int, required=True, help="total reservations including failures")
    mock.add_argument("--panel", choices=PANELS, default="minimal")
    mock.add_argument("--repeats", type=int, default=1)
    mock.add_argument("--staged", action="store_true", help="minimal first, then hidden, ladder and controls")
    mock.add_argument("--stop-after", type=int, help="pause after this many additional calls")
    group = mock.add_mutually_exclusive_group()
    group.add_argument("--dry-run", action="store_true")
    group.add_argument("--resume", action="store_true")
    for name in ("replay", "score", "simulate"):
        task = commands.add_parser(name)
        task.add_argument("pilot", type=Path)
        if name != "simulate":
            task.add_argument("directory", type=Path)
        if name == "score":
            task.add_argument("--compare", type=Path)
        task.add_argument("--out", type=Path, help="new report file, defaults to stdout")
    args = parser.parse_args()
    try:
        if args.command in ("reproduce", "verify"):
            if args.history:
                print("Verified Phase 2B. Historical synthetic cues", json.dumps(historical_audit(args.history)))
            if args.command == "reproduce":
                create(args.pilot)
            info = verify(args.pilot)
            print(f"Verified {info['sites']} development sites and {info['worlds']} admissible worlds.")
            print("Panel sizes", json.dumps(info["counts"]))
            print("Post-hoc cue checks", json.dumps(posthoc(generate())))
            print("Phase 2C SHA-256", PIN.read_text().strip())
            if args.command == "reproduce":
                result = simulations(args.pilot)
                print("MOCK scenarios verified", ", ".join(result["scenarios"]))
            print("No inference. Review private/audit.json for sampling leakage before proceeding.")
            return
        if args.command == "packet":
            write_new(args.out, packet(args.pilot))
            print(f"Wrote blinded prompts to {args.out}. No answers included.")
            return
        if args.command == "run":
            config = Config(Model(args.mock), args.panel, args.budget, args.repeats, args.staged)
            result = run(args.pilot, args.directory, config, resume=args.resume,
                         dry_run=args.dry_run, stop_after=args.stop_after)
        elif args.command == "replay":
            summary, records = replay(args.pilot, args.directory)
            result = {**summary, "records": records}
        elif args.command == "score":
            result = score(args.pilot, args.directory, args.compare)
        else:
            result = simulations(args.pilot)
        data = json_bytes(result, pretty=True)
        if getattr(args, "out", None):
            write_new(args.out, data)
            print(f"Wrote {args.out} (MOCK only).")
        else:
            print(data.decode(), end="")
    except FileExistsError as exc:
        parser.error(f"refusing to overwrite {exc.filename}")
    except KeyboardInterrupt:
        parser.exit(130, "Interrupted. Replay before resuming the same MOCK run.\n")
    except (OSError, sqlite3.Error, KeyError, TypeError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
