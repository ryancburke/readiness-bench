# Phase 3F · Reproduce the local model results

[Results](phase3f-live-results.md) · [Frozen panel and analysis](phase3f-plan.md)
· [Supplementary questions](phase3f-substitution.md) · [Earlier archive audit](phase3f-operations.md)

## Offline replay

Use Python 3.11+ with SQLite. These commands do not run inference or
need model files. Start in the repository root with a fresh directory.

```sh
python3 -m unittest -v
python3 -m readiness_bench.phase3f create runs/review-3f-live
python3 -m readiness_bench.phase3f verify runs/review-3f-live
for model in 4b 14b gemma
do
  python3 -m readiness_bench.phase3f audit runs/review-3f-live "$model" "docs/phase3f-evidence/$model" > "runs/review-3f-live/$model.json"
  cmp "runs/review-3f-live/$model.json" "docs/phase3f-evidence/$model/score.json"
done
python3 -m readiness_bench.phase3f compare runs/review-3f-live docs/phase3f-evidence > runs/review-3f-live/comparison.json
cmp runs/review-3f-live/comparison.json docs/phase3f-evidence/comparison.json
python3 -m readiness_bench.phase3f_substitution runs/review-3f-live docs/phase3f-evidence > runs/review-3f-live/substitution.json
cmp runs/review-3f-live/substitution.json docs/phase3f-evidence/substitution.json
```

An empty `cmp` result with a successful exit indicates byte identity.
These steps regenerate the input text and keys, validate each recorded
archive and recompute all scores and paired estimates. The
[regression tests](../tests/test_phase3f_archive.py) pin the archive
digests and check the visible evidence, anomalous replies and effect
directions. The exact local recordings are separate from synthetic tests.
Hashes detect changes relative to the committed files. They cannot
independently authenticate the original machine.

## Reading the evidence

Each of [4B](phase3f-evidence/4b/), [14B](phase3f-evidence/14b/)
and [Gemma](phase3f-evidence/gemma/) contains the run manifest,
verbatim response rows, timing, scores and a digest. The same row
index connects `prompts.jsonl`, `private/key.jsonl` and each
`responses.jsonl`. The public controller passed only the single
prompt to the native model context. The evaluator alone uses the key.
Presentation alternates remain separate from the main analyses.

The [comparison](phase3f-evidence/comparison.json) uses the field names
in the [score guide](phase3f-operations.md). For example, the supplied
`guided-compact.14b-4b` entry subtracts the 4B guidance gain from the
14B guidance gain. The report reverses that difference and the two
interval endpoints to express the original protocol's lightweight-minus-
larger convention. The files retain the frozen direction throughout.

The [supplementary estimates](phase3f-evidence/substitution.json)
compare an alternative using less support with the 4B baseline.
Counts are ordered 4B first, then the alternative. The difference is
alternative minus baseline. These questions were recorded in
`1a13b00` after dispatch began and before inspecting responses.
The primary panel, runner and scoring code remained at `50a9a9f`.
The supplementary module reads archives and never invokes an engine.

## Original execution record

All three workers verified the original [model and native input
identities](../readiness_bench/phase3f/pins.json). They ran sequentially
using the existing local assets. One user turn per input, greedy,
seed 31001, 2,048-token context and 32 generated tokens per call.
No tools, network, prior turns or shared conversation. These commands
document generation. They are unnecessary for replay. A new experiment
would require separate authorization and new ledger paths.

```sh
python3 -m readiness_bench.phase3f run runs/phase3f/inputs 4b runs/phase3f/observed-4b --assets runs/phase3a/assets --budget 864
python3 -m readiness_bench.phase3f run runs/phase3f/inputs 14b runs/phase3f/observed-14b --assets runs/phase3a/assets --weights runs/phase3b/large/model --budget 864
python3 -m readiness_bench.phase3f run runs/phase3f/inputs gemma runs/phase3f/observed-gemma --assets runs/phase3a/assets --weights runs/phase3e/model --budget 864
```

After every worker exited, `score` read each local ledger with
`runs/phase3f/pilot` and exported to a fresh archive directory. The
original ledgers and weights stay outside Git. Each SQLite integrity
check passed. All 2,592 reservations matched ordered responses and
raw record hashes. Independent tokenization matched all input receipts
and generated-token counts including stops. Numeric checks rejoined
the Phase 3D meter assignments to the raw runs and verified every
derived value at the displayed precision. Python 3.12.12 and 3.15.3
produced byte-identical score and comparison files.
