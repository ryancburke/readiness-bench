"""Optional local counter. Reads tokenizer JSON only. No chat runtime or model weights."""

import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from readiness_bench.phase4a.measure import wrap


def measure(public: Path, snapshots: dict[str, Path]):
    import tokenizers

    raw = public.read_bytes()
    messages = [json.loads(row) for row in raw.splitlines()]
    if not all(set(row) == {"id","prompt"} for row in messages):
        raise ValueError("unexpected input")
    result = dict(public_sha256=hashlib.sha256(raw).hexdigest(),
                  version=tokenizers.__version__, measurements={})
    for model, path in snapshots.items():
        prev = ROOT/"docs"/"phase3f-evidence"/model/"run.json"
        identity = json.loads(prev.read_bytes())["worker"]
        if path.name != "tokenizer.json" or path.is_symlink() or path.stat().st_size>40_000_000:
            raise ValueError("expected local tokenizer.json")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != identity["files_sha256"]["tokenizer.json"] or tokenizers.__version__ != identity["runtime"]["tokenizers"]:
            raise ValueError("tokenizer drift")
        tokenizer = tokenizers.Tokenizer.from_str(raw.decode())
        tokenizer.no_truncation()
        tokenizer.no_padding()
        rows, h = [], hashlib.sha256()
        for message in messages:
            text = wrap(model, message["prompt"])
            encoded = tokenizer.encode(text, add_special_tokens=False)
            ids = encoded.ids
            if tokenizer.decode(ids, skip_special_tokens=False) != text:
                raise ValueError("failed input round trip")
            h.update(json.dumps([message["id"],ids],separators=(",",":")).encode()+b"\n")
            starts = [s for s,e in encoded.offsets]
            positions = [bisect_right(starts, m.start())-1 for m in re.finditer(r"^(?:id=)?(?:N|Co)\d+ ",text,re.M)]
            rows.append([len(ids), positions[0], positions[-1]])
        result["measurements"][model] = dict(tokenizer_sha256=digest, token_stream_sha256=h.hexdigest(), rows=rows)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("destination", type=Path)
    for name in ("4b","14b","gemma"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    measured = measure(args.public, {name: vars(args)[name] for name in ("4b","14b","gemma")})
    with args.destination.open("x", encoding="utf-8") as output:
        print(json.dumps(measured, sort_keys=True, separators=(",",":")), file=output)
