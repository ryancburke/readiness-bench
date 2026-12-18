"""Only the explicit run command needs the MLX runtime or the nine local files."""

import hashlib
import json
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from ..experiment.pilot import sha
from ..local.assets import pinned, runtime_spec
from ..local.process import Process, profile
from ..local.schedule import design

MODULE = Path(__file__).parent
PIN = "bb5e67e17fff4b332bdcf02bb46b75449d56d5e948a6721acda1e19853cf1446"


def pins() -> dict:
    return json.loads(pinned(MODULE / "pins.json", PIN))


def provenance() -> dict:
    spec = pins()
    return dict(model=spec["repo"], revision=spec["revision"], precision=spec["precision"],
                license=spec["license"], files_sha256={k: v["sha256"] for k, v in spec["files"].items()},
                code_sha256={"worker.py": spec["worker_sha256"]})


def verify_files(weights: Path) -> dict:
    spec = pins()
    if weights.is_symlink() or set(spec["files"]) != {p.name for p in weights.iterdir()}:
        raise ValueError("unexpected snapshot inventory")
    for name, info in spec["files"].items():
        p = weights / name
        if p.is_symlink() or not p.is_file() or p.stat().st_size != info["size"]:
            raise ValueError(f"invalid model file {name}")
        with p.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != info["sha256"]:
                raise ValueError(f"snapshot hash mismatch for {name}")
    if sha((MODULE / "worker.py").read_bytes()) != spec["worker_sha256"]:
        raise ValueError("changed worker")
    return provenance()


def validate_identity(identity: dict) -> None:
    fixed = provenance() | dict(runtime=runtime_spec(), stop_ids=[1, 106],
                                network_denied=True, canary_denied=True)
    if (any(identity[k] != v for k, v in fixed.items())
            or not identity["device"] or not identity["worker_python"]):
        raise ValueError("isolation, runtime or model identity mismatch")


@contextmanager
def worker(assets: Path, weights: Path):
    identity = verify_files(weights)
    assets = assets.resolve(strict=True)
    spec = design()
    canary = assets / "denied-canary"
    if not canary.exists():
        canary.touch(exist_ok=False)
    if canary.is_symlink() or not canary.is_file() or canary.read_bytes():
        raise ValueError("invalid canary")
    with TemporaryDirectory(dir=assets) as temp:
        sandbox = profile(assets, Path(temp))
        sandbox += f"\n(deny file-read-data (subpath {json.dumps(str(assets / 'model'))}))"
        sandbox += f"\n(allow file-read-data (subpath {json.dumps(str(weights.resolve()))}))\n"
        env = {"HOME": temp, "TMPDIR": temp, "PATH": "/usr/bin:/bin", "HF_HOME": temp,
               "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
               "TRANSFORMERS_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
        command = ["/usr/bin/sandbox-exec", "-p", sandbox, str(assets / "venv/bin/python"),
                   "-I", "-B", "-u", "-c", (MODULE / "worker.py").read_text()]
        with subprocess.Popen(command, cwd=temp, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              close_fds=True) as child:
            try:
                engine = Process(child)
                settings = {k: spec[k] for k in ("seed", "memory_budget_gib", "context_limit")}
                settings.update(runtime=runtime_spec(), weights=str(weights.resolve()))
                identity.update(engine.request(settings, 120))
                validate_identity(identity)
                yield engine, identity
            finally:
                child.stdin.close()
                if child.poll() is None:
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()
