# Phase 3C · Reproducing the diagnostics

[Design and analysis plan](phase3c-plan.md) · [Earlier local comparison](phase3b-comparison-results.md)

## Offline replay

Use standard-library Python 3.11+ with SQLite on macOS or Linux. Run
from the repository root. Choose a new directory for `create`. All other
offline commands below can read it repeatedly.

```sh
python3 -m unittest -v
python3 -m readiness_bench.phase3c create runs/review-3c
python3 -m readiness_bench.phase3c verify runs/review-3c
python3 -m readiness_bench.phase3c audit runs/review-3c 4b docs/phase3c-evidence/4b
python3 -m readiness_bench.phase3c audit runs/review-3c 14b docs/phase3c-evidence/14b
python3 -m readiness_bench.phase3c compare runs/review-3c docs/phase3c-evidence
```

The last command checks both archives and prints the expected contents
of `docs/phase3c-evidence/comparison.json`. No model installation or
network access is needed. The model-specific `score.json` files contain
the action counts, usage, policy strata, presentation checks and reasons
for any missing credit. `responses.jsonl` keeps the original response
and its receipt for each scheduled call. `run.json` records the model,
worker, inputs and settings. The archive digest covers these three files
and timing. It detects accidental edits and provides no trusted signature.

### Reading a contrast

In `contrasts_pp`, `named-coded.14b` means the accuracy on named fields
minus that on coded fields for 14B. `named-coded.interaction` subtracts
the 14B gain from the 4B gain. `named.14b-4b` subtracts 4B from 14B on
the named condition. Values are percentage points. The `pairs` counts
start with the subtracted condition, so gains are improvements in the
first named condition. `matched_eight_pp` recalculates the entire
contrast on the same eight sites under each presentation.
`spans_both_signs` requires a strictly positive and strictly negative
value somewhere among the four presentations. It can be true even if
the base contrast is zero.

In `score.json` the `base` counts are the main results. `matched_eight`
reports that fixed subset separately. `changes` compares each altered
presentation with the subset's base, mapping a relabeled choice back to
the original line. For `missing`, the top-level change counts cover only
the four decisive pairs. The nested `ambiguous` entry covers the other
four. Both-abstain is recorded separately from same-line consistency.
An invalid response is a completed call without a valid action.
All-scheduled scores keep failures, interruptions and missing slots.

## Execution record for the two local blocks

These commands document the original invocation. Running them again
would generate new model outputs and requires separate authorization.
The original ledgers are write-once. Never substitute a second attempt.
The [previous runbook](phase3b-operations.md) describes the two local
snapshots, pinned runtime and Mac isolation. Acquisition is outside this
phase. The generator and evaluator use `pilot/private`. Only a copy of
the frozen public schedule goes in the dispatch directory.

```sh
python3 -m readiness_bench.phase3c create runs/phase3c/pilot
mkdir runs/phase3c/public
cp runs/phase3c/pilot/prompts.jsonl runs/phase3c/public/
python3 -m readiness_bench.phase3c run runs/phase3c/public 4b runs/phase3c/observed-4b \
  --assets runs/phase3a/assets --budget 576
python3 -m readiness_bench.phase3c run runs/phase3c/public 14b runs/phase3c/observed-14b \
  --assets runs/phase3a/assets --weights runs/phase3b/large/model --budget 576
```

Each worker verifies all 576 native chat tokenizations before any
generation. The 14B non-thinking template adds four tokens. Stops and
peak memory are checked after each generation. The 12 GiB guard applies
to the worker. Total machine memory can exceed that limit. An interruption
can leave a reserved slot without a response. The ledger records that
distinction and disallows automatic retries.

After the worker closes, use `score` on the local ledger. It works for
an incomplete run as well. A first export uses `--export` with a fresh
destination. Omit the export option for a read-only replay.

```sh
python3 -m readiness_bench.phase3c score runs/phase3c/pilot 4b runs/phase3c/observed-4b
python3 -m readiness_bench.phase3c score runs/phase3c/pilot 14b runs/phase3c/observed-14b
```
