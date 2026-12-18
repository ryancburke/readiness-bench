"""The fixed single-model Phase 3B check. Only 'run' starts the worker."""

import argparse
import json
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from .dispatch import LOCAL, replay, run
from .panel import BUDGET, CAP, SCHEDULE_SHA, VERSION, schedule

ARCHIVE = Path(__file__).resolve().parents[2] / "docs" / "phase3b-swap-evidence"
FILES = ("run.json", "responses.jsonl", "score.json", "timing.json")


def digest(path: Path) -> str:
    return sha(json_bytes({k: sha((path / k).read_bytes()) for k in FILES}))


def audit(path: Path = ARCHIVE) -> dict:
    from .analysis import score
    if digest(path) != (ARCHIVE / "archive.sha256").read_text().strip():
        raise ValueError("archive digest mismatch")
    manifest = json.loads((path / "run.json").read_bytes())
    rows = list(map(json.loads, (path / "responses.jsonl").read_bytes().splitlines()))
    result = score(manifest, rows, json.loads((path / "timing.json").read_bytes()))
    if result["source"] != LOCAL or json_bytes(result, pretty=True) != (path / "score.json").read_bytes():
        raise ValueError("archive score mismatch")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("plan")
    commands.add_parser("audit")
    live = commands.add_parser("run")
    live.add_argument("directory", type=Path)
    live.add_argument("--assets", required=True, type=Path)
    live.add_argument("--budget", type=int, required=True, choices=[BUDGET])
    report = commands.add_parser("score")
    report.add_argument("directory", type=Path)
    report.add_argument("--export", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        from .analysis import targets
        result = {"version": VERSION, "scheduled": len(schedule()), "references_verified": len(targets()),
                  "cap": CAP, "schedule_sha256": SCHEDULE_SHA}
    elif args.command == "run":
        from ..calibration.dispatch import worker
        if args.directory.exists():
            parser.error("recording already exists")
        with worker(args.assets, CAP) as (engine, identity):
            run(args.directory, engine, identity)
        result = {"recorded": BUDGET, "directory": str(args.directory)}
    elif args.command == "score":
        from .analysis import score
        manifest, rows, timing = replay(args.directory)
        result = score(manifest, rows, timing)
        if args.export:
            path = args.export
            path.mkdir(exist_ok=False)
            write_new(path / "run.json", json_bytes(manifest, pretty=True))
            write_new(path / "responses.jsonl", jsonl(rows))
            write_new(path / "timing.json", json_bytes(timing))
            write_new(path / "score.json", json_bytes(result, pretty=True))
            write_new(path / "archive.sha256", (digest(path) + "\n").encode())
    else:
        result = audit()
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
