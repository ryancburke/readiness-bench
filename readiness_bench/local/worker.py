"""Standalone MLX worker. Supplied as source to isolated Python, without project imports."""

import ctypes
import hashlib
import importlib.metadata
import json
import os
import platform
import resource
import sys
from pathlib import Path

ASSETS = Path(os.environ["HOME"]).parent


def isolation_check():
    sandbox_check = ctypes.CDLL(None).sandbox_check
    if sandbox_check(os.getpid(), b"network-outbound", 0) != 1:
        raise RuntimeError("outbound network guard missing")
    try:
        (ASSETS / "denied-canary").read_bytes()
    except PermissionError:
        return
    raise RuntimeError("file access guard missing")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def encode(tokenizer, prompt, context, limit):
    messages = [{"role": "user", "content": prompt}]
    chat = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    if chat != "<|im_start|>user\n" + prompt + "<|im_end|>\n<|im_start|>assistant\n":
        raise ValueError("unexpected template or extra message")
    ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                        truncation=False)
    if (ids != tokenizer.encode(chat, add_special_tokens=False)
            or tokenizer.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False) != chat
            or len(ids) + limit > context):
        raise ValueError("chat tokenization mismatch or context overflow")
    return ids, {"prompt_sha256": digest(prompt), "chat_sha256": digest(chat),
                 "tokens_sha256": digest(json.dumps(ids)), "input_tokens": len(ids)}


def send(data):
    print(json.dumps(data, allow_nan=False, sort_keys=True), flush=True)


def main():
    isolation_check()
    spec = json.loads(sys.stdin.readline())
    versions = {name: importlib.metadata.version(name) for name in spec["runtime"]}
    if versions != spec["runtime"]:
        raise RuntimeError("MLX environment drift")
    import mlx.core as mx
    from mlx_lm import load, stream_generate

    if not mx.metal.is_available():
        raise RuntimeError("expected Apple Metal")
    mx.set_default_device(mx.gpu)
    mx.set_memory_limit(spec["memory_budget_gib"] << 30)
    mx.random.seed(spec["seed"])
    model, tokenizer = load(str(ASSETS / "model"),
                            tokenizer_config={"local_files_only": True, "trust_remote_code": False})
    tokenizer.eos_token_ids = json.loads((ASSETS / "model/generation_config.json").read_bytes())["eos_token_id"]

    def memory():
        return max(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, mx.get_peak_memory())

    if memory() > spec["memory_budget_gib"] << 30:
        raise RuntimeError("model exceeds working memory budget")
    send({"runtime": versions, "device": mx.metal.device_info()["device_name"],
          "worker_python": platform.python_version(), "network_denied": True, "canary_denied": True,
          "stop_ids": sorted(tokenizer.eos_token_ids)})
    for raw in sys.stdin:
        op, prompt = json.loads(raw)
        if not isinstance(prompt, str) or op not in ("encode", "generate"):
            raise ValueError("invalid worker request")
        limit = spec["output_limit"]
        tokens, info = encode(tokenizer, prompt, spec["context_limit"], limit)
        if op == "encode":
            send(info)
            continue
        # The default sampler in this fixed MLX-LM version is argmax. A new
        # generator creates a fresh KV cache and detokenizer on every call.
        text = []
        for response in stream_generate(model, tokenizer, tokens, max_tokens=limit, prompt_cache=None):
            text.append(response.text)
        if response.prompt_tokens != info["input_tokens"]:
            raise RuntimeError("runtime tokenization mismatch")
        send({"input": info, "text": "".join(text), "finish": response.finish_reason,
              "output_tokens": response.generation_tokens, "peak_bytes": memory()})


if __name__ == "__main__":
    main()
