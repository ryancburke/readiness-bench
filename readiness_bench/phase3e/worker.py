"""Isolated MLX worker for Gemma 3 12B text. No project imports, key or tool interface."""

import ctypes
import hashlib
import importlib.metadata
import json
import os
import platform
import resource
import sys
from pathlib import Path


def emit(value):
    print(json.dumps(value, allow_nan=False), flush=True)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def encode(tokenizer, prompt, context, limit):
    options = dict(add_generation_prompt=True)
    messages = [{"role": "user", "content": prompt}]
    chat = tokenizer.apply_chat_template(messages, tokenize=False, **options)
    expected = "<bos><start_of_turn>user\n" + prompt + "<end_of_turn>\n<start_of_turn>model\n"
    ids = tokenizer.apply_chat_template(messages, tokenize=True, truncation=False, **options)
    if (chat != expected or ids[:2] != [2, 105] or ids.count(2) != 1 or ids != tokenizer.encode(chat, add_special_tokens=False)
            or tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False) != chat
            or len(ids) + limit > context):
        raise ValueError("unexpected template, tokenization or input overflow")
    return ids, dict(prompt_sha256=digest(prompt), chat_sha256=digest(chat),
                     tokens_sha256=digest(json.dumps(ids)), input_tokens=len(ids))


def main():
    if ctypes.CDLL(None).sandbox_check(os.getpid(), b"network-outbound", 0) != 1:
        raise RuntimeError("network guard missing")
    try:
        (Path(os.environ["HOME"]).parent / "denied-canary").read_bytes()
    except PermissionError:
        pass
    else:
        raise RuntimeError("file guard missing")
    spec = json.loads(sys.stdin.readline())
    versions = {k: importlib.metadata.version(k) for k in spec["runtime"]}
    if versions != spec["runtime"]:
        raise RuntimeError("runtime drift")

    import mlx.core as mx
    from mlx_lm import load, stream_generate
    if not mx.metal.is_available():
        raise RuntimeError("requires Metal")
    mx.set_default_device(mx.gpu)
    budget = spec["memory_budget_gib"] << 30
    mx.set_memory_limit(budget)
    mx.random.seed(spec["seed"])
    model, tokenizer = load(spec["weights"], tokenizer_config={"local_files_only": True, "trust_remote_code": False})
    if (tokenizer.bos_token_id != 2 or tokenizer.eos_token_id != 1
            or tokenizer.convert_tokens_to_ids("<end_of_turn>") != 106
            or sorted(tokenizer.eos_token_ids) != [1, 106]):
        raise ValueError("unexpected native turn markers or stop IDs")

    def peak():
        return max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, mx.get_peak_memory())

    if peak() > budget:
        raise RuntimeError("weight load exceeds worker budget")
    emit(dict(runtime=versions, device=mx.metal.device_info()["device_name"],
              worker_python=platform.python_version(), network_denied=True,
              canary_denied=True, stop_ids=sorted(tokenizer.eos_token_ids)))
    for raw in sys.stdin:
        op, prompt, cap = json.loads(raw)
        if op not in ("encode", "generate") or not isinstance(prompt, str) or cap not in (32, 128):
            raise ValueError("invalid request")
        ids, info = encode(tokenizer, prompt, spec["context_limit"], cap)
        if op == "encode":
            emit(info)
            continue
        chunks = []
        for response in stream_generate(model, tokenizer, ids, max_tokens=cap, prompt_cache=None):
            chunks.append(response.text)
        if response.prompt_tokens != len(ids):
            raise ValueError("prompt length mismatch")
        emit(dict(input=info, text="".join(chunks), finish=response.finish_reason,
                  output_tokens=response.generation_tokens, peak_bytes=peak()))


if __name__ == "__main__":
    main()
