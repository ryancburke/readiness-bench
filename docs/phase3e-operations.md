# Phase 3E · Reproduce the Gemma comparison

[Study plan](phase3e-plan.md) · [Results](phase3e-results.md) · [Prior study](phase3d-operations.md)

## Offline review

Run from the root with Python 3.11+ and SQLite. These commands create two
new directories under `runs/` and use the committed recordings. They do
not require model weights, an inference runtime or network access.
Use unused names for the two directories on each fresh review.

```sh
python3 -m unittest -v
python3 -m readiness_bench.phase3d create runs/review-3e-pilot
python3 -m readiness_bench.phase3e stage runs/review-3e-pilot runs/review-3e-public
python3 -m readiness_bench.phase3e audit runs/review-3e-public interface docs/phase3e-evidence/interface
python3 -m readiness_bench.phase3e audit runs/review-3e-pilot panel docs/phase3e-evidence/panel
python3 -m readiness_bench.phase3e compare runs/review-3e-pilot docs/phase3e-evidence \
  --baselines docs/phase3d-evidence --controls runs/review-3e-public > runs/review-3e-pilot/comparison.json
cmp runs/review-3e-pilot/comparison.json docs/phase3e-evidence/comparison.json
```

`stage` recreates the two public JSONL files from the original schedules
and checks their fingerprints. It excludes private keys, cases and run
metadata. For the live study the corresponding existing public files
were copied and checked for byte equality with a fresh reconstruction.

`audit` verifies each recording and re-scores the original text. The
`interface` block covers the 60 Phase 3A.1 calls and 12 label-swap
calls in the original Phase 3B order. The `panel` block covers every
Phase 3D call. Each archive contains `run.json` (identity, settings and
input receipts), `responses.jsonl` (attempt states and raw outputs),
`timing.json` and `score.json`. The archive digest covers all four.
Hashes detect changes relative to the pinned files. They cannot by
themselves authenticate the machine or the origin of the responses.

`compare` audits both Gemma blocks and both pinned Qwen recordings.
It verifies the same call ID, prompt hash and output cap at every
position. See [the Phase 3D field guide](phase3d-operations.md) for
the score fields. In `comparison.json`, `comparisons.4b` uses Qwen 4B
as the left configuration and `comparisons.14b` uses Qwen 14B. Both
use Gemma on the right. Each `contrasts_pp` entry gives a paired
estimate in percentage points, a whole-site interval and sensitivity
to the four presentations on the eight designated factories.

- A cell ending in `.gemma-4b` or `.gemma-14b` measures Gemma accuracy
  minus Qwen accuracy in that cell.
- The gain ending in `.interaction` measures Qwen gain minus Gemma gain.
  For example, a positive `rates-raw.interaction` indicates a larger
  gain for Qwen from the full computational preparation.
- `substitution` compares Gemma coded raw to Qwen named rates under
  the two supplied policies. Every site contributes both policies.
- `token_deltas` counts differences in native input tokens between
  otherwise matched prompts, including presentation checks. For
  example, `rates-raw` counts every rates prompt against its raw twin.

## Live run record

Only `run` invokes a model. The commands below document the completed
local procedure. Repeating them is a new inference experiment and
requires fresh ledger paths and explicit authorization. For offline
review use the commands above.

The [snapshot pins](../readiness_bench/phase3e/pins.json) specify the
repository, exact revision and nine files under `runs/phase3e/model`.
The public [text model snapshot](https://huggingface.co/mlx-community/gemma-3-text-12b-it-4bit/tree/83eda451975103fff6f11e97bf75cd0f1c61af2c)
was acquired over HTTPS using revision-specific resolve URLs. Verify
upstream large-file SHA-256 digests and Git blob IDs for smaller files
before relying on the SHA-256 inventory. The model stays outside Git.
Use the [existing environment](../readiness_bench/local/mlx-requirements.txt)
at `runs/phase3a/assets/venv`. The worker checks package versions and
requires macOS sandbox-exec and Apple Silicon Metal. No remote model
code, credentials or other inference service is used.

```sh
python3 -m readiness_bench.phase3e run runs/phase3e/public interface runs/phase3e/observed-interface \
  --assets runs/phase3a/assets --weights runs/phase3e/model --budget 72
python3 -m readiness_bench.phase3e score runs/phase3e/public interface runs/phase3e/observed-interface \
  --export docs/phase3e-evidence/interface

# Review the checks before starting the panel
python3 -m readiness_bench.phase3e run runs/phase3e/public panel runs/phase3e/observed-panel \
  --assets runs/phase3a/assets --weights runs/phase3e/model --budget 1296
python3 -m readiness_bench.phase3e score runs/phase3d/pilot panel runs/phase3e/observed-panel \
  --export docs/phase3e-evidence/panel
```

The controller reserves each call in SQLite before dispatch. The
worker sees only a single prompt, operation and cap per request.
The model sees the single native chat turn. It has no tools.
A technical failure stops dispatch, preserving completed, failed,
interrupted and missing slots. Score an existing ledger without
`--export` to avoid creating files. Ledger and archive destinations
refuse overwrites. The 12 GiB guard checks the larger of process peak
resident memory and MLX peak allocation. It cannot measure whole-system
memory, power or data preparation costs. Exact re-generation can vary
with hardware and runtime. Re-scoring the fixed records is deterministic.
