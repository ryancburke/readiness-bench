# Phase 3F · Reproduction and execution

[Study plan](phase3f-plan.md) · [Retrospective results](phase3f-results.md) · [Volunteer guide](phase3f-review/README.md)

## Reproduce the offline work

Use Python 3.11+ with SQLite from the repository root. Start with
unused directory names. No network, model runtime or credentials
are required for these checks.

```sh
python3 -m unittest -v
python3 -m readiness_bench.phase3d create runs/check-3f-sources
python3 -m readiness_bench.phase3f history runs/check-3f-sources > runs/check-3f-sources/history.json
python3 -m readiness_bench.phase3f deferral runs/check-3f-sources > runs/check-3f-sources/deferral.json
cmp runs/check-3f-sources/history.json docs/phase3f-evidence/history.json
cmp runs/check-3f-sources/deferral.json docs/phase3f-evidence/deferral.json
python3 -m readiness_bench.phase3f create runs/check-3f-panel
python3 -m readiness_bench.phase3f verify runs/check-3f-panel
python3 -m readiness_bench.phase3f worksheets runs/check-3f-forms
```

`history` and `deferral` take a reconstructed **Phase 3D** directory.
They verify the pinned digests of both Qwen archives and the Gemma
archive, audit each recorded response against the original prompts,
and retain base rows for the retrospective analysis. Each model
has 288 groups of three actions. Historical variants stay outside
the main estimates. The mechanical agreement check is labeled
`simulated_from_two_replies`. The binary deferral diagnostic was
added after inspecting the archived triplets. Its intervals use
the same 2,000 site draws as Phase 3D. A constant bootstrap describes
lack of observed variation only.

`create` and `verify` work on a **Phase 3F** directory. Its two files
are `prompts.jsonl` and `private/key.jsonl`. The original source facts
are regenerated from the Phase 3D generator. The independent
[visible-text tests](../tests/test_phase3f_evidence.py) reconstruct
all targets using integer cross products, decimal comparison and
policy lookup. They verify the original line decisions, manipulations,
answer order, balance and resistance to a simple energy shortcut.

`worksheets` generates 12 standalone offline forms. See the
[review guide](phase3f-review/README.md) for assignment and scoring.
Only give a participant their own HTML file. The unit tests use
synthetic replies. They provide no evidence of volunteer performance.

## Native preflight without generation

The commands below use the original local snapshots and environment
on Apple Silicon. Make a separate directory containing only the
public file. These commands do not call `generate`.

```sh
mkdir runs/check-3f-public
cp runs/check-3f-panel/prompts.jsonl runs/check-3f-public/
python3 -m readiness_bench.phase3f preflight runs/check-3f-public 4b --assets runs/phase3a/assets
python3 -m readiness_bench.phase3f preflight runs/check-3f-public 14b --assets runs/phase3a/assets --weights runs/phase3b/large/model
python3 -m readiness_bench.phase3f preflight runs/check-3f-public gemma --assets runs/phase3a/assets --weights runs/phase3e/model
```

The [input pins](../readiness_bench/phase3f/pins.json) bind each
configuration to its last observed identity. They also bind the
ordered receipts of all 864 inputs. For an independent check, use
each local `tokenizer.json` directly with added special tokens disabled,
preserving the literal native delimiters in
[Qwen 4B](../readiness_bench/local/worker.py),
[Qwen 14B](../readiness_bench/comparison/worker14.py) and
[Gemma](../readiness_bench/phase3e/worker.py). Each receipt records
SHA-256 of the UTF-8 prompt, chat and JSON-encoded token IDs, plus
the input token count. The aggregate hashes the ordered list with
the repository's canonical `json_bytes` function. All three native
workers passed the [preflight](phase3f-evidence/preflight.json).
These checks validate identity, isolation and tokenization only.

## Separate live experiment

Only `run` dispatches new generations. Use it only with explicit
authorization, a separate fresh ledger per model and the corresponding
asset arguments from preflight. Use the same public schedule directory
for all three models. Do not retry failed slots or replace earlier
ledgers. The following example describes one future block.

```sh
python3 -m readiness_bench.phase3f run runs/check-3f-public 4b runs/new-3f-4b --assets runs/phase3a/assets --budget 864
python3 -m readiness_bench.phase3f score runs/check-3f-panel 4b runs/new-3f-4b --export runs/new-3f-recordings/4b
python3 -m readiness_bench.phase3f audit runs/check-3f-panel 4b runs/new-3f-recordings/4b
```

The two other model identifiers are `14b` and `gemma`. The public
controller reserves each call in SQLite before dispatch. One fresh
user message enters the model. The isolated worker has no tools,
conversation history or network access. The controller checks
the model receipt on every call. The evaluator is a separate command
requiring the original key. Omit `--export` to re-score an existing
ledger without creating a new recording. Incomplete runs preserve
failed, interrupted and missing states.

With three genuine archives in their corresponding subdirectories,
`python3 -m readiness_bench.phase3f compare runs/check-3f-panel runs/new-3f-recordings`
verifies the entire schedule and each recording, then computes paired
contrasts. Mock recordings are ineligible.

## Reading the prospective scores

- `known` aggregates 96 supplied decisions per task. The two policy
  states share each of the 48 factories. `presentation` evaluates
  one change at a time on eight designated factories, mapping labels
  back for the entity swap. The route task swaps rate column aliases.
- `policy` splits 24 stable and 24 reversal factories. It records
  joint success, actions under all three rule states and the subset
  where separate column lookup and single-rate comparison both
  succeeded. Conditioning on those successes is descriptive.
- `pairs` gives gains, losses and completed-pair sensitivity.
  `decision_to_defer` scores the decision to act independently
  from identifying the right line.
- `contrasts_pp` reports percentage points. For example,
  `guided-compact.gemma-4b` subtracts the Qwen 4B guidance gain from
  Gemma's gain. Paired differences retain each site and all its
  conditions in the same resample. Subset presentation checks do
  not contribute extra sites.
