"""Optional local tokenizer replay. No model loader, inference runtime or network."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def count(public, model, tokenizer_file):
    import tokenizers

    plan = json.loads((Path(__file__).parent / "design.json").read_bytes())
    spec = plan["models"][model]
    info = (ROOT / spec["source"]).read_bytes()
    if sha256(info).hexdigest() != spec["sha256"]:
        raise ValueError("unrecognised snapshot")
    worker = json.loads(info)["worker"]
    if tokenizer_file.name != "tokenizer.json" or tokenizer_file.is_symlink() or tokenizer_file.stat().st_size > 40_000_000:
        raise ValueError("requires a local tokenizer file")
    data = tokenizer_file.read_bytes()
    digest = sha256(data).hexdigest()
    if digest != worker["files_sha256"]["tokenizer.json"] or tokenizers.__version__ != worker["runtime"]["tokenizers"]:
        raise ValueError("wrong tokenizer or package")
    tokenizer = tokenizers.Tokenizer.from_str(data.decode())
    tokenizer.no_truncation()
    tokenizer.no_padding()
    raw = public.read_bytes()
    rows, h = [], sha256()
    for line in raw.splitlines():
        p = json.loads(line)
        if set(p) != {"prompt", "id"}:
            raise ValueError("unexpected envelope")
        text = p["prompt"]
        if model == "gemma":
            wrapped = "<bos><start_of_turn>user\n" + text + "<end_of_turn>\n<start_of_turn>model\n"
        else:
            wrapped = "<|im_start|>user\n" + text + "<|im_end|>\n<|im_start|>assistant\n"
            if model in ("14b", "9b"):
                wrapped += "<think>\n\n</think>\n\n"
        enc = tokenizer.encode(wrapped, add_special_tokens=False)
        if tokenizer.decode(enc.ids, skip_special_tokens=False) != wrapped:
            raise ValueError("template round trip failed")
        h.update(json.dumps([p["id"], enc.ids], separators=(",", ":")).encode() + b"\n")
        # First record or verified case and final output directive in the native turn.
        first = wrapped.find("\nRecords Table\n")
        if first < 0:
            first = wrapped.index("\n1 ")
        rows.append([len(enc.ids), enc.char_to_token(first + 1), enc.char_to_token(wrapped.rindex("\nReturn ") + 1)])
    return dict(model=model, version=tokenizers.__version__, public_sha256=sha256(raw).hexdigest(),
                tokenizer_sha256=digest, token_stream_sha256=h.hexdigest(), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("public", type=Path)
    parser.add_argument("model", choices=("4b", "14b", "9b", "gemma"))
    parser.add_argument("tokenizer", type=Path)
    args = parser.parse_args()
    print(json.dumps(count(args.public, args.model, args.tokenizer), sort_keys=True, separators=(",", ":")))
