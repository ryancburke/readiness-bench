"""Verify the frozen public model snapshot locally before starting the process."""

import hashlib
import json
from pathlib import Path

from ..experiment.pilot import sha

MODULE = Path(__file__).parent
MODEL_PIN = "6d312dc3bb490ca7ede271cbad52cc3df860c29b559c03a4e3f512cdb999a2c1"
RUNTIME_PIN = "d93321251ae9cf32c2f6eacb1def7f0662d4585646b745ed4a5c551cef701157"


def pinned(name: str, expected: str) -> str:
    data = (MODULE / name).read_bytes()
    if sha(data) != expected:
        raise ValueError(f"{name} changed")
    return data.decode()


def model_spec() -> dict:
    return json.loads(pinned("model.json", MODEL_PIN))


def runtime_spec() -> dict:
    return dict(line.split("==") for line in pinned("mlx-requirements.txt", RUNTIME_PIN).splitlines())


def verify_model(path: Path) -> dict:
    spec = model_spec()
    if path.is_symlink() or {p.name for p in path.iterdir()} != set(spec["files"]):
        raise ValueError("unexpected files in model directory")
    actual = {}
    for name, info in spec["files"].items():
        p = path / name
        if not p.is_file() or p.is_symlink() or p.stat().st_size != info["size"]:
            raise ValueError(f"unexpected model file {name}")
        with p.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if "sha256" in info:
            valid = digest == info["sha256"]
        else:
            header = f"blob {info['size']}\0".encode()
            valid = hashlib.sha1(header + p.read_bytes(), usedforsecurity=False).hexdigest() == info["git_blob"]
        if not valid:
            raise ValueError(f"content verification failed for {name}")
        actual[name] = digest
    return {"model": spec["repo"], "revision": spec["revision"], "license": spec["license"],
            "files_sha256": actual, "precision": "4-bit, group 64"}
