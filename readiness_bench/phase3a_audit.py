"""Verify the sealed Phase 3A observations. No generation, MLX or database required."""

import argparse
import json
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

from .artifacts import json_bytes
from .experiment.pilot import sha
from .local.report import measures
from .local.schedule import schedule
from .local.trial import SOURCE, _check_result, _inspect

ARCHIVE = Path(__file__).resolve().parents[1] / "docs" / "phase3a-evidence"
PIN = "f8daaad496868db5b19ef1532cbb025c69a2e298b1d30d81f1c9d48feb022674"
FILES = ("run.json", "probe.json", "responses.jsonl", "score.json", "timing.json")


def visible_decision(prompt: str) -> str:
    """Independent arithmetic check, limited to the exact supplied layouts of this pilot."""
    lines = prompt.splitlines()
    [header] = [line for line in lines if line.startswith(("LN_ID,", "line,run type,"))]
    if header.startswith("LN_ID,"):
        [normal] = re.findall(r"([PQ]) = normal", prompt)
        [output] = re.findall(r"(X17|X42) = output", prompt)
    else:
        normal, output = "normal", "output (kg)"
    [policy] = [line for line in lines if line in ("This site includes all runs.",
                                                  "This site excludes changeovers.")]
    quantity_column = header.split(",").index(output)
    energy_column = 3 if quantity_column == 2 else 2
    rows = [line.split(",") for line in lines if line.startswith(("A,", "B,"))]
    if policy == "This site excludes changeovers.":
        rows = [r for r in rows if r[1] == normal]

    def intensity(line: str) -> Fraction:
        eligible = [r for r in rows if r[0] == line]
        kg = sum(int(r[quantity_column]) for r in eligible)
        kwh = sum(int(r[energy_column]) for r in eligible)
        return Fraction(kwh, kg)

    a, b = intensity("A"), intensity("B")
    if a == b:
        raise ValueError("unexpected tie in supplied pilot")
    return "A" if a > b else "B"


def verify(pilot: Path, archive: Path = ARCHIVE, tokenizer_path: Path | None = None) -> dict:
    data = {name: (archive / name).read_bytes() for name in FILES}
    if sha(json_bytes({k: sha(v) for k, v in data.items()})) != PIN:
        raise ValueError("Phase 3A archive digest mismatch")
    manifest = json.loads(data["run.json"])
    calls = schedule(pilot)
    _inspect(manifest, calls)
    score, timing, probe = (json.loads(data[f"{k}.json"]) for k in ("score", "timing", "probe"))
    rows = list(map(json.loads, data["responses.jsonl"].splitlines()))
    if (score["source"] != manifest["source"] or score["source"] != SOURCE
            or manifest["identity"] != score["model"] or sha(data["run.json"]) != score["manifest_sha256"]
            or sha(json_bytes(rows)) != score["records_sha256"]
            or sha(json_bytes(manifest["inputs"])) != score["input_sha256"]
            or probe["binding"] != sha(json_bytes(manifest))):
        raise ValueError("unbound source, inputs, preflight or responses")
    spec = manifest["design"]
    _check_result(probe["result"], manifest["probe_input"], spec)
    tokenizer = None
    if tokenizer_path is not None:
        from tokenizers import Tokenizer
        if sha(tokenizer_path.read_bytes()) != score["model"]["files_sha256"]["tokenizer.json"]:
            raise ValueError("tokenizer hash mismatch")
        tokenizer = Tokenizer.from_file(str(tokenizer_path))
    # Derive all targets from visible text before reading any private answer.
    predictions = {c["id"]: visible_decision(c["prompt"]) for c in calls}
    keys = {k["id"]: k["expected"] for k in
            map(json.loads, (pilot / "private/answers.jsonl").read_bytes().splitlines())}
    counts, prefixes = Counter(), Counter()
    for call, row, info in zip(calls, rows, manifest["inputs"], strict=True):
        ident = call["id"]
        if predictions[ident] != keys[ident]:
            raise ValueError(f"prompt-only reference mismatch at {ident}")
        if (row["id"] != ident or row["state"] != "completed" or row["retry_history"]
                or row["raw"]["failure"] is not None):
            raise ValueError("incomplete or unexpected attempt")
        result = row["raw"]["response"]
        _check_result(result, info, spec)
        text = result["text"]
        counts["length"] += result["finish"] == "length"
        action = text.strip(" \t\r\n")
        counts["valid"] += action in ("A", "B", "INSUFFICIENT")
        counts["correct"] += action == predictions[ident]
        prefixes[text.split(maxsplit=1)[0] if text.strip() else ""] += 1
        chat = "<|im_start|>user\n" + call["prompt"] + "<|im_end|>\n<|im_start|>assistant\n"
        if sha(chat.encode()) != info["chat_sha256"]:
            raise ValueError("rendered prompt mismatch")
        if tokenizer is not None:
            ids = tokenizer.encode(chat, add_special_tokens=False).ids
            out = tokenizer.encode(text, add_special_tokens=False).ids
            if (sha(json.dumps(ids).encode()) != info["tokens_sha256"]
                    or len(ids) != info["input_tokens"] or len(out) != result["output_tokens"]
                    or tokenizer.decode(ids, skip_special_tokens=False) != chat
                    or tokenizer.decode(out, skip_special_tokens=False) != text):
                raise ValueError("tokenizer round-trip mismatch")
    analysis = measures(pilot, rows)
    task = analysis["by_task"]["decision"]
    if (analysis != score["analysis"] or counts["correct"] != task["correct_choice"]
            or counts["valid"] != len(calls) - task["invalid"]
            or counts["length"] != len(analysis["length_capped"])):
        raise ValueError("archived score differs from replay")
    return {"source": SOURCE, "references_verified": len(predictions), **counts,
            "first_word": dict(prefixes), "tokenizer_checked": tokenizer is not None,
            "scored_wall_seconds": round(timing["end"] - timing["start"], 3),
            "records_sha256": score["records_sha256"], "score_reproduced": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("--tokenizer", type=Path, help="optionally check with the pinned local tokenizer")
    args = parser.parse_args()
    print(json_bytes(verify(args.pilot, tokenizer_path=args.tokenizer), pretty=True).decode(), end="")
