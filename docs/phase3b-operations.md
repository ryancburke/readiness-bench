# Phase 3B · Reproduction and safeguards

[Pre-generation design](phase3b-comparison-plan.md) · [Earlier review](phase3b-swap-results.md)

## Offline verification

Use Python 3.11+ with SQLite on macOS or Linux. Run from the repository root.
Use a fresh destination. Building, verifying, replaying and scoring never
load model weights. A new copy of the experiment can be checked as follows.

```sh
python3 -m unittest -v
python3 -m readiness_bench.comparison create runs/review-3b
python3 -m readiness_bench.comparison verify runs/review-3b
python3 -m readiness_bench.comparison audit runs/review-3b 4b docs/phase3b-evidence/4b
```

`panel.jsonl` contains the fixed 288-call common schedule. `interface.jsonl`
contains the original 60 calibration and 12 swap prompts for the new model.
Both contain only opaque IDs, prompt text, hashes and output limits.
`private/key.jsonl` and `private/sites.jsonl` are for the evaluator. Keep
them separate from the worker and any blinded reviewer. The SHA-256 files
bind the panel, presentation schedule and expected chat tokenizations.

The archive per block keeps the original manifest, all raw responses,
timing, score and a digest over the other four files. The checksum guards
against accidental edits. It is not a trusted signature. The full audit
regenerates all synthetic data and keys, checks schedule pairing, worker
identity and receipts, and reproduces the score. The source SQLite ledgers
and model assets stay under ignored local paths.

## Three operations that are distinct

- The `verify` command checks the design and pins. It does not start a
  subprocess for inference.
- `check` loads one local model under the sandbox and verifies the native
  chat template and all token IDs. It generates no replies. `run` is
  the only generation command. It repeats preflight before dispatch.
- `score` reads an existing ledger, keeps all scheduled slots and optionally
  exports a new archive. `audit` checks an existing archive offline.
  `compare` requires all three real archives and matches the 4B and 14B
  schedules before computing any between-model effect.

After all blocks exist, use the following offline command.

```sh
python3 -m readiness_bench.comparison compare runs/review-3b docs/phase3b-evidence
```

## Recreating a live environment

This is documentation for separately approved acquisitions and runs.
Do not start a new ledger to replace an unsuccessful observation.

The [4B setup](phase3a-operations.md) supplies the frozen MLX environment
and baseline. The [14B snapshot manifest](../readiness_bench/comparison/model-14b.json)
fixes 10 files and their exact revision. External traffic is needed only
for obtaining missing public assets. No benchmark inputs belong in a
download request. With authorisation to download the 14B snapshot, a fresh
copy can be prepared using the following recipe.

```sh
python3 - <<'PY'
from pathlib import Path
import subprocess
from readiness_bench.comparison.runtime import model_spec, verify_large

pin = model_spec()
dest = Path("runs/phase3b/large/model")
dest.mkdir(parents=True, exist_ok=False)
url = f"https://huggingface.co/{pin['repo']}/resolve/{pin['revision']}/"
for name in pin["files"]:
    subprocess.run(["curl", "-q", "--proto", "=https", "--proto-redir", "=https",
                    "-fsSL", url + name, "-o", str(dest / name)], check=True)
print(verify_large(dest))
PY
```

The 14B worker uses the same pinned runtime as 4B. It enforces
`enable_thinking=False` and checks the four extra template tokens.
Input user text is identical across models. Both models use a fresh
cache and a single message per call. Every response includes the original
tokenization receipts, generated length and finish reason. The worker
cannot read the pilot or private references and verifies its network
restriction. This is a local containment measure on the tested Mac.

For each **authorised** block, first stage a public-only directory by
copying `panel.jsonl` and `interface.jsonl` there. Use `4b` with budget
288 for the baseline, `interface` with budget 72 for the larger model's
controls, and `14b` with budget 288 for the larger model's paired panel.
Only the latter two require the `--weights` path. For example, the
baseline invocation and subsequent ledger replay use these commands.

```sh
python3 -m readiness_bench.comparison check runs/phase3b/public 4b \
  --assets runs/phase3a/assets
python3 -m readiness_bench.comparison run runs/phase3b/public 4b \
  runs/phase3b/observed-4b --assets runs/phase3a/assets --budget 288
python3 -m readiness_bench.comparison score runs/phase3b/pilot 4b \
  runs/phase3b/observed-4b
```

For the larger model, add `--weights runs/phase3b/large/model` to check
and run commands. Use distinct recording paths for the two blocks. Pass
`--export docs/phase3b-evidence/<block>` once during scoring to create
each new portable archive. Replaying a ledger requires no model or network.

The runner refuses an existing directory and reserves every attempt
before dispatch. It never automatically retries, resumes, changes caps,
selects prompts or replaces the model. If a failure interrupts the
schedule, preserve its directory. Score that partial ledger to see
failed, interrupted and missing outcomes. Startup time is separate from
the per-block processing budget. The MLX memory setting and post-response
peak checks cannot enforce a whole-machine cap between measurements.
