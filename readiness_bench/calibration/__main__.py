"""Fixed local calibration and offline audit. Only 'run' can start inference."""

import argparse
import json
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from .dispatch import LOCAL, replay, run
from .panel import ARMS, BUDGET, SCHEDULE_SHA, VERSION, schedule

ARCHIVE = Path(__file__).resolve().parents[2] / "docs" / "phase3a1-evidence"
FILES = ("run.json", "responses.jsonl", "score.json", "timing.json")


def audit(path: Path = ARCHIVE) -> dict:
    from .analysis import score
    data = {name: (path / name).read_bytes() for name in FILES}
    digest = sha(json_bytes({k: sha(v) for k, v in data.items()}))
    if digest != (ARCHIVE / "archive.sha256").read_text().strip():
        raise ValueError("calibration archive digest mismatch")
    manifest = json.loads(data["run.json"])
    rows = list(map(json.loads, data["responses.jsonl"].splitlines()))
    result = score(manifest, rows, json.loads(data["timing.json"]))
    if result["source"] != LOCAL or json_bytes(result, pretty=True) != data["score.json"]:
        raise ValueError("calibration archive score mismatch")
    return {"verified": digest, "source": result["source"], "states": result["states"],
            "label_candidate": result["label_candidate"], "json_screen": result["json_screen"],
            "valid": {k: v["valid"] for k, v in result["arms"].items()}}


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
        result = {"version": VERSION, "scheduled": len(schedule()), "arms": ARMS,
                  "schedule_sha256": SCHEDULE_SHA}
    elif args.command == "audit":
        result = audit()
    elif args.command == "run":
        run(args.assets, args.directory)
        result = {"recorded": BUDGET, "directory": str(args.directory)}
    else:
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
            hashes = {k: sha((path / k).read_bytes()) for k in FILES}
            write_new(path / "archive.sha256", (sha(json_bytes(hashes)) + "\n").encode())
    print(json_bytes(result, pretty=True).decode(), end="")


if __name__ == "__main__":
    main()
