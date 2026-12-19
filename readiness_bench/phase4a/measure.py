"""Optional standalone token counter. Opens local tokenizer JSON only, never model weights."""

import argparse
import hashlib
import json
import re
from bisect import bisect_right
from pathlib import Path


def wrap(model: str, prompt: str) -> str:
    if model == "gemma":
        return "<bos><start_of_turn>user\n" + prompt + "<end_of_turn>\n<start_of_turn>model\n"
    text = "<|im_start|>user\n" + prompt + "<|im_end|>\n<|im_start|>assistant\n"
    if model == "14b":
        return text + "<think>\n\n</think>\n\n"
    if model == "4b":
        return text
    raise ValueError("unrecognised tokenizer")


def measure(public: Path, snapshots: dict, *, runs_per_case=6) -> dict:
    import tokenizers  # optional, offline regeneration only

    contents = public.read_bytes()
    prompts = list(map(json.loads, contents.splitlines()))
    if any(set(p) != {"id", "prompt"} for p in prompts):
        raise ValueError("expected only the public schedule")
    result = dict(public_sha256=hashlib.sha256(contents).hexdigest(),
                  version=tokenizers.__version__, measurements={})
    for model, path in snapshots.items():
        prior = Path(__file__).resolve().parents[2] / "docs" / "phase3f-evidence" / model / "run.json"
        identity = json.loads(prior.read_bytes())["worker"]
        if path.name != "tokenizer.json" or path.is_symlink() or path.stat().st_size > 40_000_000:
            raise ValueError("expected local tokenizer.json")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != identity["files_sha256"]["tokenizer.json"] or tokenizers.__version__ != identity["runtime"]["tokenizers"]:
            raise ValueError("tokenizer drift")
        tokenizer = tokenizers.Tokenizer.from_str(raw.decode())
        tokenizer.no_truncation()
        tokenizer.no_padding()
        rows, h = [], hashlib.sha256()
        for msg in prompts:
            chat = wrap(model, msg["prompt"])
            encoded = tokenizer.encode(chat, add_special_tokens=False)
            ids = encoded.ids
            if tokenizer.decode(ids, skip_special_tokens=False) != chat:
                raise ValueError("native input did not round-trip")
            h.update(json.dumps([msg["id"], ids], separators=(",", ":")).encode() + b"\n")
            # Find first occurrence of each record at the beginning of a data line.
            starts = [a for a, _ in encoded.offsets]
            pos = {}
            for m in re.finditer(r"^([RN][0-9]+) ", chat, re.M):
                pos.setdefault(m[1], bisect_right(starts, m.start()) - 1)
            runs = [i for k, i in pos.items() if k.startswith("R")]
            notices = [i for k, i in pos.items() if k.startswith("N")]
            if len(runs) != runs_per_case or len(notices) != 6:
                raise ValueError("could not locate all case records")
            rows.append([len(ids), runs[0], notices[0], notices[-1]])
        result["measurements"][model] = dict(tokenizer_sha256=digest, token_stream_sha256=h.hexdigest(), rows=rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("destination", type=Path)
    for name in ("4b", "14b", "gemma"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--runs", type=int, default=6, choices=(6, 8))
    args = parser.parse_args()
    measured = measure(args.public, {name: vars(args)[name] for name in ("4b", "14b", "gemma")},
                       runs_per_case=args.runs)
    with args.destination.open("x", encoding="utf-8") as output:
        print(json.dumps(measured, sort_keys=True, separators=(",", ":")), file=output)
