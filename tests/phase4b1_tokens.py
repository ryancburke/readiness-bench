"""Optional local tokenizer cross-check. No model load, inference or network."""

import hashlib
import json
import sys
from pathlib import Path


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def encode(prompts, small, large):
    from tokenizers import Tokenizer
    records = list(map(json.loads, prompts.read_bytes().splitlines()))
    if len(records) != 64:
        raise ValueError("unexpected call count")
    result = {}
    for model, weights in (("4b", small), ("14b", large)):
        t = Tokenizer.from_file(str(weights / "tokenizer.json"))
        receipts, positions = [], set()
        for call in records:
            text = call["prompt"]
            chat = "<|im_start|>user\n" + text + "<|im_end|>\n<|im_start|>assistant\n"
            if model == "14b":
                chat += "<think>\n\n</think>\n\n"
            enc = t.encode(chat, add_special_tokens=False)
            if t.decode(enc.ids, skip_special_tokens=False) != chat or len(enc.ids) + 32 > 2048:
                raise ValueError("changed text or over-length request")
            # Offsets are measured in the full native turn, including special tokens.
            starts = [chat.index(text), chat.index(" higher " if " higher " in text else " lower ")]
            starts += [i + 1 for i, char in enumerate(chat) if char == "\n" and i < chat.index("<|im_end|>")]
            positions.add(tuple(next(j for j, (a, b) in enumerate(enc.offsets) if a <= pos < b)
                                for pos in starts))
            receipts.append(dict(prompt_sha256=digest(text), chat_sha256=digest(chat),
                                 tokens_sha256=digest(json.dumps(enc.ids)), input_tokens=len(enc.ids)))
        if len(positions) != 1 or len({r["input_tokens"] for r in receipts}) != 1:
            raise ValueError("token length or line alignment differs")
        result[model] = dict(positions=positions.pop(), inputs=receipts)
    return result


if __name__ == "__main__":
    print(json.dumps(encode(*map(Path, sys.argv[1:])), sort_keys=True))
