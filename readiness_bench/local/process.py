"""A single offline Metal worker with no history, credentials or access to the pilot tree."""

import json
import os
import select
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from .assets import MODULE, runtime_spec, verify_model
from .schedule import design


def profile(assets: Path, scratch: Path) -> str:
    blocked = {Path.home().resolve(), MODULE.resolve().parents[1], assets}
    deny = " ".join(f"(subpath {json.dumps(str(p))})" for p in sorted(blocked))
    return f"""(version 1)
    (allow default)
    (deny network*)
    (deny file-read-data file-write* {deny})
    (allow file-read-data (subpath {json.dumps(str(assets/'venv'))})
                      (subpath {json.dumps(str(assets/'model'))}))
    (allow file-read-data file-write* (subpath {json.dumps(str(scratch))}))
    """


class Process:
    def __init__(self, process: subprocess.Popen):
        self.process = process

    def request(self, data, timeout: float) -> dict:
        if self.process.poll() is not None:
            raise RuntimeError("worker unavailable")
        self.process.stdin.write(json_bytes(data))
        self.process.stdin.flush()
        deadline = time.monotonic() + timeout
        line = bytearray()
        while not line.endswith(b"\n"):
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.process.stdout], [], [], remaining)[0]:
                raise TimeoutError("local worker timeout")
            chunk = os.read(self.process.stdout.fileno(), 8192)
            if not chunk or len(line) > 65536:
                raise RuntimeError("invalid worker response or worker exit")
            line.extend(chunk)
        return json.loads(line)

    def tokenize(self, prompt: str) -> dict:
        return self.request(["encode", prompt], 30)

    def generate(self, prompt: str, timeout: float) -> dict:
        return self.request(["generate", prompt], timeout)


@contextmanager
def worker(path: Path):
    if not Path("/usr/bin/sandbox-exec").is_file():
        raise RuntimeError("Phase 3A requires sandbox-exec on Apple Silicon")
    assets = path.resolve(strict=True)
    spec = design()
    identity = verify_model(assets / "model")
    code = (MODULE / "worker.py").read_bytes()
    identity["code_sha256"] = {p.name: sha(p.read_bytes()) for p in sorted(MODULE.glob("*.py"))}
    probe = assets / "denied-canary"
    if not probe.exists():
        probe.touch(exist_ok=False)
    if not probe.is_file() or probe.is_symlink() or probe.read_bytes():
        raise ValueError("unexpected canary file")
    with TemporaryDirectory(dir=assets) as temp:
        sandbox = profile(assets, Path(temp))
        env = {"HOME": temp, "TMPDIR": temp, "PATH": "/usr/bin:/bin",
               "HF_HOME": temp, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1",
               "TRANSFORMERS_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
        command = ["/usr/bin/sandbox-exec", "-p", sandbox, str(assets / "venv/bin/python"),
                   "-I", "-B", "-u", "-c", code.decode()]
        with subprocess.Popen(command, cwd=temp, env=env, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, close_fds=True) as child:
            try:
                engine = Process(child)
                settings = {k: spec[k] for k in ("seed", "output_limit", "context_limit", "memory_budget_gib")}
                settings["runtime"] = runtime_spec()
                status = engine.request(settings, 90)
                if (status["runtime"] != settings["runtime"] or not status["network_denied"]
                        or not status["canary_denied"] or status["stop_ids"] != [151643, 151645]):
                    raise RuntimeError("worker did not verify configuration and isolation")
                yield engine, {**identity, **status}
            finally:
                child.stdin.close()
                if child.poll() is None:
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        child.kill()
