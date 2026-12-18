# Phase 3A · Reproduce and inspect the local pilot

[Results](phase3a-results.md) · [Frozen plan](phase3a-plan.md) ·
[Scoring plan](statistical-analysis-plan.md) · [Volunteer review](phase2c-operations.md)

## Audit without weights or inference

Run in a checkout with Python 3.11+ and SQLite on macOS or Linux. Use a
fresh directory for generated files. The archive is included in this branch.
No credentials, hardware accelerator, downloads or paid services are required.

```sh
python3 -m unittest -v
python3 -m readiness_bench.experiment reproduce runs/audit-3a
python3 -m readiness_bench.local plan runs/audit-3a
python3 -m readiness_bench.phase3a_audit runs/audit-3a
```

Expected audit output includes `references_verified = 96`, `length = 96`,
`valid = 0`, `correct = 0` and `score_reproduced = true`. This reads all
96 recorded responses, recomputes the references using only rendered
evidence before checking the key and recalculates the entire analysis.
The default check uses the standard library. The optional tokenizer check
below also compares token IDs for inputs and round-trips the saved outputs.

### What the files contain

| Archived file | Contents |
|---|---|
| [run.json](phase3a-evidence/run.json) | Frozen design, host, runtime, file and code identities and inputs as ordered hashes and token counts |
| [probe.json](phase3a-evidence/probe.json) | Separate non-business generation for operational preflight |
| [responses.jsonl](phase3a-evidence/responses.jsonl) | All ordered attempts, unedited output text, finish reason, timing, memory, input hashes and usage. No answer key |
| [timing.json](phase3a-evidence/timing.json) | Scored start and end from the local wall clock, in Unix seconds |
| [score.json](phase3a-evidence/score.json) | Replayed counts, operational flags, paired estimates, reference controls and resource summaries |

The archive pin covers all five files. It detects changed data relative to
the checked-in verifier. It does not authenticate the computer or protect
against someone replacing the code and the data together. The original
append-only SQLite ledger, generated pilot, model and environment remain
local under the ignored `runs/phase3a` path. Only the portable evidence is
versioned. Do not send these materials, reference files or results to
volunteers before they return their blinded work.

### Original machine

From the repository root these commands check the live-run ledger and
compare its score with the preserved copy without calling the model.
The `public` folder contains only the Phase 2C manifest, schedule and
prompts. The separate `pilot` tree includes private scoring material.

```sh
python3 -m readiness_bench.local replay runs/phase3a/public runs/phase3a/observed
python3 -m readiness_bench.local score runs/phase3a/pilot runs/phase3a/observed \
  --out runs/phase3a/score-check.json
cmp docs/phase3a-evidence/score.json runs/phase3a/score-check.json
runs/phase3a/assets/venv/bin/python -B -m readiness_bench.phase3a_audit \
  runs/phase3a/pilot --tokenizer runs/phase3a/assets/model/tokenizer.json
```

`--out` refuses overwrites. Choose another filename if needed. The
optional tokenizer check loads a local tokenizer file using `tokenizers`.
It never imports MLX or loads weights. Live ledger SHA-256 at archival
was `3d4cac58067cea9238c7efd02c6d6d261601d46dd8e75514418f6c91b4223c62`.
The canonical record digest independent of SQLite file representation is
`5cb8414bfbe0b410a4fb71c3c9357b946b2f7eb1265d38df545c027b5cbe01de`.

## How the original live run was prepared

**The authorised run has finished.** The following sections document
preparation and dispatch for reproducibility. A new live run would be
a separate experiment. It requires its own authorisation and budget.
Do not attempt to fill in or improve the archived observations.

### Optional acquisition with explicit approval

The tested machine used Apple Silicon, macOS 15.4.1, Python 3.15.3
for the driver and 3.12.12 in a separate worker environment. The
[model pin](../readiness_bench/local/model.json) identifies the
[public 4-bit MLX conversion](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit/tree/50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b)
of [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507).
The model metadata specifies Apache 2.0. No weights are committed.
The [worker lock](../readiness_bench/local/mlx-requirements.txt) fixes
package versions. Python wheels are selected for the host by version,
without a binary hash lock. Hardware, numerical libraries and kernels
can affect live output even with a fixed seed.

The only network-dependent setup steps were acquiring public packages,
model metadata and model files. Here is a recipe for a fresh environment
using installed `uv`, `curl` and Python 3.12. It uses no login or token.
No prompt content is part of installation.

```sh
set -eu
base="$PWD/runs/replication-3a"
mkdir -p "$base/assets/tmp"
python3.12 -m venv --without-pip "$base/assets/venv"
env -i HOME="$base/assets/tmp" PATH="/opt/homebrew/bin:/usr/bin:/bin" \
  "$(command -v uv)" --no-config --no-python-downloads --no-cache pip install \
  --python "$base/assets/venv/bin/python" --only-binary :all: \
  --index-url https://pypi.org/simple -r readiness_bench/local/mlx-requirements.txt
python3 - "$base/assets/model" <<'PY'
import subprocess
import sys
from pathlib import Path
from readiness_bench.local.assets import model_spec, verify_model

model = model_spec()
dest = Path(sys.argv[1])
dest.mkdir(exist_ok=False)
url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/"
for name in model["files"]:
    subprocess.run(["curl", "-q", "-fsSL", "--proto", "=https", "--proto-redir",
                    "=https", "-o", str(dest / name), url + name], check=True)
print(verify_model(dest))
PY
```

The local checker requires the exact file set, rejects symlinks, verifies
sizes and publisher SHA-256 or Git blob identifiers and computes SHA-256
for every file. The weight file is 2,263,022,417 bytes. Its SHA-256 is
`2a73c6c248601ab904e035548abd8e6abb65ea27dcb5f342fb0a8910eb44173f`.
Neither the check nor the run command downloads an absent model.

### Local-only preparation and historical dispatch command

```sh
base="$PWD/runs/replication-3a"
python3 -m readiness_bench.experiment reproduce "$base/pilot"
mkdir "$base/public"
cp "$base/pilot/manifest.json" "$base/pilot/prompts.jsonl" \
   "$base/pilot/schedule.jsonl" "$base/public/"
python3 -m readiness_bench.local plan "$base/public"
python3 -m readiness_bench.local check "$base/public" \
  --assets "$base/assets" --out "$base/token-check.json"
```

`check` loads the local model and tokenizes without generating. The
expected digest of the 96 templated inputs and their token receipts is
`b55ad14dd9387daa77abab2ed991ef2fff3c2b9ad8d05fffda0e7b2ca7c0c618`.
All templates are required to round-trip exactly. The driver preflights
the schedule again on dispatch and compares the receipts at generation.
The original dispatch used `base="$PWD/runs/phase3a"` and this command.

```sh
python3 -m readiness_bench.local run "$base/public" "$base/observed" \
  --assets "$base/assets" --budget 96
```

The runner uses [MLX LM](https://github.com/ml-explore/mlx-lm)
`stream_generate` with the pinned default argmax sampler, a fresh KV cache
and the model's two stop IDs. Each model input contains only one user
message. No private key, filesystem tool, previous chat, scoring prompt,
fixture, trial ID or answer schema beyond the original prompt reaches the
model. No external inference service is configured.

The worker launches under macOS `sandbox-exec` with a temporary home,
isolated interpreter, stripped environment, offline flags, disabled
outbound networking and data access restrictions on the home directory,
checkout and asset tree. Read exceptions allow the pinned runtime and model
and a temporary directory permits scratch files. The worker checks its
network policy and verifies that reading a protected canary fails. The
profile permits OS libraries and Metal. It is specific to the tested host
and does not provide general confinement for arbitrary third-party code.
Early tokenizer-only checks exposed missing virtual-environment and working
directory access. These were fixed before generation. No scored request
was used to debug the launch.

### Failures and interpretation

- One directory binds one design and machine configuration. Existing runs
  refuse overwrite. Preflight has a separate reservation and receipt.
  The scored budget excludes the one smoke call. The fixed budget applies
  to one ledger. Starting a fresh directory would consume a new budget.
- The driver reserves a call before sending it. A missing reply for a
  reserved slot counts as interrupted. A transport exception is recorded
  as a failure and halts dispatch. A manual `--resume` on an eligible
  interruption requires the original binding and skips spent slots.
  Failed, expired or over-memory trials stop for review. Incomplete
  preflights cannot be reissued through resume.
- The worker configures an MLX allocation limit. The driver also checks
  the two reported memory peaks after replies. Memory outside MLX can
  exceed the budget between checks. The 90-second
  request and 30-minute scored-run budgets are distinct from startup.
- Replay never generates. Private scoring validates the whole Phase 2C
  artifact set before grading the scheduled rows. The exact action is
  obtained only by trimming outer space, tab, CR and LF. There is no
  fallback parser. A valid abstention on a solvable case is unnecessary.
  Unavailable actions include invalid text, failures and missing replies.
  Raw completion status alone says nothing about decision availability.
