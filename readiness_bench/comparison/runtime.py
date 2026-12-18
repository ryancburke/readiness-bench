"""Verify the additional model locally. Reuse the original sandbox and MLX environment."""

import hashlib
import json
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from ..calibration.dispatch import worker as baseline
from ..calibration.panel import WORKER_SHA
from ..experiment.pilot import sha
from ..artifacts import json_bytes
from ..local.assets import runtime_spec
from ..local.process import Process, profile
from ..local.schedule import design

MODULE = Path(__file__).parent
PIN = "2a7634368014d4df008cee78e65bf5c523ab30e5a026e1f2cd67cbf0e2bc096c"


def model_spec() -> dict:
    data = (MODULE / "model-14b.json").read_bytes()
    if sha(data) != PIN:
        raise ValueError("model pin drift")
    return json.loads(data)


def verify_large(path: Path) -> dict:
    model = model_spec()
    if path.is_symlink() or set(model["files"]) != {p.name for p in path.iterdir()}:
        raise ValueError("unexpected files in 14B snapshot")
    actual = {}
    for name, info in model["files"].items():
        p = path / name
        if p.is_symlink() or not p.is_file() or p.stat().st_size != info["size"]:
            raise ValueError(f"invalid model file {name}")
        with p.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if "sha256" in info:
            valid = digest == info["sha256"]
        else:
            body = f"blob {info['size']}\0".encode() + p.read_bytes()
            valid = hashlib.sha1(body, usedforsecurity=False).hexdigest() == info["git_blob"]
        if not valid:
            raise ValueError(f"model hash mismatch for {name}")
        actual[name] = digest
    return dict(model=model["repo"], revision=model["revision"], precision="4-bit, group 64",
                license=model["license"], files_sha256=actual,
                code_sha256={"worker14.py": sha((MODULE / "worker14.py").read_bytes())})


def validate_identity(block: str, identity: dict) -> None:
    if block == "4b":
        if sha(json_bytes(identity)) != WORKER_SHA:
            raise ValueError("baseline identity changed")
        return
    spec = model_spec()
    if (identity["model"] != spec["repo"] or identity["revision"] != spec["revision"]
            or identity["runtime"] != runtime_spec() or identity["stop_ids"] != [151643, 151645]
            or not identity["network_denied"] or not identity["canary_denied"]
            or set(identity["files_sha256"]) != set(spec["files"])
            or any(identity["files_sha256"][k] != v["sha256"]
                   for k, v in spec["files"].items() if "sha256" in v)):
        raise ValueError("14B isolation, runtime or model identity mismatch")


@contextmanager
def worker(block: str, assets: Path, weights: Path | None):
    if block == "4b":
        with baseline(assets, 32) as pair:
            yield pair
        return
    if weights is None:
        raise ValueError("the 14B snapshot is required")
    identity = verify_large(weights)
    assets = assets.resolve(strict=True)
    spec = design()
    canary = assets / "denied-canary"
    if not canary.exists():
        canary.touch(exist_ok=False)
    if canary.is_symlink() or not canary.is_file() or canary.read_bytes():
        raise ValueError("invalid canary")
    with TemporaryDirectory(dir=assets) as temp:
        sandbox = profile(assets, Path(temp))
        sandbox += f"\n(allow file-read-data (subpath {json.dumps(str(weights.resolve()))}))\n"
        env = {"HOME": temp, "TMPDIR": temp, "PATH": "/usr/bin:/bin", "HF_HOME": temp,
               "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
               "TRANSFORMERS_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
        command = ["/usr/bin/sandbox-exec", "-p", sandbox, str(assets / "venv/bin/python"),
                   "-I", "-B", "-u", "-c", (MODULE / "worker14.py").read_text()]
        with subprocess.Popen(command, cwd=temp, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              close_fds=True) as child:
            try:
                engine = Process(child)
                settings = {k: spec[k] for k in ("seed", "memory_budget_gib", "context_limit")}
                settings.update(runtime=runtime_spec(), weights=str(weights.resolve()))
                identity.update(engine.request(settings, 120))
                validate_identity(block, identity)
                yield engine, identity
            finally:
                child.stdin.close()
                if child.poll() is None:
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()
