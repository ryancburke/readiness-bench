"""Verify the frozen baseline or launch the separate, offline 9B environment."""

import hashlib
import json
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes
from ..calibration.dispatch import worker as baseline
from ..experiment.pilot import sha
from ..local.process import Process, profile
from ..local.schedule import design
from .panel import ROOT, pin


def version_map() -> dict[str, str]:
    lines = (ROOT / "requirements.txt").read_text().splitlines()
    return dict(line.split()[0].split("==") for line in lines)


def provenance() -> dict:
    meta = json.loads((ROOT / "model.json").read_bytes())
    return dict(model=meta["repo"], revision=meta["revision"], license=meta["license"],
                files_sha256={k: v["sha256"] for k, v in meta["files"].items()},
                precision="4-bit, group 64", code_sha256={"worker9.py": sha((ROOT / "worker9.py").read_bytes())})


def verify(weights: Path) -> dict:
    files = json.loads((ROOT / "model.json").read_bytes())["files"]
    if weights.is_symlink() or set(files) != {p.name for p in weights.iterdir()}:
        raise ValueError("unexpected snapshot contents")
    for name, info in files.items():
        path = weights / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size != info["size"]:
            raise ValueError(f"wrong snapshot file {name}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != info["sha256"]:
                raise ValueError(f"snapshot digest mismatch for {name}")
    return provenance()


@contextmanager
def worker(model: str, assets: Path):
    if model == "4b":
        with baseline(assets, 32) as pair:
            yield pair
        return
    if model != "9b":
        raise ValueError("unapproved configuration")
    assets = assets.resolve(strict=True)
    identity = verify(assets / "model")
    code = (ROOT / "worker9.py").read_text()
    canary = assets / "denied-canary"
    if not canary.exists():
        canary.touch(exist_ok=False)
    if canary.is_symlink() or not canary.is_file() or canary.read_bytes():
        raise ValueError("unexpected canary")
    with TemporaryDirectory(dir=assets) as temp:
        env = {"HOME": temp, "TMPDIR": temp, "PATH": "/usr/bin:/bin",
               "HF_HOME": temp, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
               "TRANSFORMERS_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
        command = ["/usr/bin/sandbox-exec", "-p", profile(assets, Path(temp)),
                   str(assets / "venv/bin/python"), "-I", "-B", "-u", "-c", code]
        with subprocess.Popen(command, cwd=temp, env=env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, close_fds=True) as child:
            try:
                engine = Process(child)
                spec = design()
                settings = {k: spec[k] for k in ("seed", "context_limit", "memory_budget_gib")}
                settings.update(runtime=version_map(), weights=str(assets / "model"))
                identity.update(engine.request(settings, 120))
                if sha(json_bytes(identity)) != pin()["worker"]["9b"]:
                    raise ValueError("worker, assets, runtime or isolation drift")
                yield engine, identity
            finally:
                child.stdin.close()
                if child.poll() is None:
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()
