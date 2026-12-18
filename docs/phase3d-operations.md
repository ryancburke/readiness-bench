# Phase 3D · Offline replay and local execution record

[Fixed design](phase3d-plan.md) · [Earlier diagnostics](phase3c-results.md)

## Reproduce the analysis without a model

Use Python 3.11+ with SQLite on macOS or Linux. Run from the repository
root with a fresh pilot directory. No model installation, service,
credentials or network access is needed for this section.

```sh
python3 -m unittest -v
python3 -m readiness_bench.phase3d create runs/review-3d
python3 -m readiness_bench.phase3d verify runs/review-3d
python3 -m readiness_bench.phase3d audit runs/review-3d 4b docs/phase3d-evidence/4b
python3 -m readiness_bench.phase3d audit runs/review-3d 14b docs/phase3d-evidence/14b
python3 -m readiness_bench.phase3d compare runs/review-3d docs/phase3d-evidence
```

`create` generates `prompts.jsonl`, `private/key.jsonl` and
`private/sites.jsonl`. The files are distinct, with one public prompt at
the same one-based row as its key and both recordings. Send a model
only the single prompt string. The public file also contains transport
IDs, limits and hashes which do not enter the model context. The
[fixed fingerprints](../readiness_bench/phase3d/pins.json) bind the
public file and the two private files separately.

`audit` regenerates the data, verifies the archive digest, local source,
worker identity, exact chat receipts, pairing and response structure,
and recomputes every task score. The digest covers the run manifest,
verbatim responses, timing and scores. It detects accidental changes.
It is not a trusted signature. `compare` verifies both archives and prints
the expected contents of `docs/phase3d-evidence/comparison.json`.

## How to read the files

- In `score.json`, `base` contains the main results for the 18 combinations,
  each from 48 sites. For example, `named.resolved.NORMAL` uses descriptive
  names, prefilled run assignments and an official rule excluding
  changeovers. The same 48 sites appear in every cell.
- `worlds` combines the three rule variants of one schema and computation
  level by site. `both_known_correct` requires the right answer under ALL
  and NORMAL. `all_three_correct` additionally requires the right action
  when the rule is withheld. The 24 reversal sites require switching
  lines and then abstaining. On the other 24 sites the same line wins
  in all three versions.
- `paired_changes` gives within-model changes from the subtracted condition
  to the first named condition. `matched_eight` reports alternate orders
  and labels on the same eight sites. `changes` maps entity labels back
  before measuring stability. In UNKNOWN cells the four ambiguous
  comparisons are in the nested `ambiguous` entry. The outer comparison
  covers four decisive pairs. Two identical wrong choices can be consistent.
- In `comparison.json`, `contrasts_pp` reports changes in percentage
  points. A cell ending `.14b-4b` subtracts 4B accuracy from 14B accuracy.
  An intervention ending `.interaction` subtracts the 14B gain from the
  4B gain. `substitution` compares 14B coded raw with 4B named and rates,
  within the same site under both supplied policies.
- `semantic_by_computation` compares the named-header gain at rates versus
  raw. `knowledge_by_schema` compares the supplied-rule gain at named versus
  coded. `knowledge_by_computation` compares that gain at rates versus raw.
  `matched_eight_pp` recalculates a contrast on the fixed subset under
  each presentation. `spans_both_signs` requires observed values strictly
  above and below zero. `constant_resamples` flags a degenerate bootstrap.

## Original local execution

The commands below document generation for the two authorized blocks.
Launching them again would create new observations. Preserve the existing
ledgers. The [Phase 3B environment](phase3b-operations.md) provides the
same verified model assets and workers. No acquisition was part of Phase 3D.

```sh
python3 -m readiness_bench.phase3d create runs/phase3d/pilot
mkdir runs/phase3d/public
cp runs/phase3d/pilot/prompts.jsonl runs/phase3d/public/
python3 -m readiness_bench.phase3d run runs/phase3d/public 4b runs/phase3d/observed-4b \
  --assets runs/phase3a/assets --budget 1296
python3 -m readiness_bench.phase3d run runs/phase3d/public 14b runs/phase3d/observed-14b \
  --assets runs/phase3a/assets --weights runs/phase3b/large/model --budget 1296
```

The controller reserves each call in SQLite before dispatch. Input and
template checks occur before generation. A stopped block keeps failed,
interrupted and missing slots. There is no automatic continuation.
The 12 GiB guard checks reported worker memory after loading and after
calls. It does not impose a machine-wide limit.

Score an existing ledger offline with the following commands. For the
first archival copy, `--export` accepts a new folder. Omit it for replay.

```sh
python3 -m readiness_bench.phase3d score runs/phase3d/pilot 4b runs/phase3d/observed-4b
python3 -m readiness_bench.phase3d score runs/phase3d/pilot 14b runs/phase3d/observed-14b
```
