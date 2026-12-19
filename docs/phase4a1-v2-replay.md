# Phase 4A.1 v2 · Offline replay and review

Use Python 3.12 or later from the repository root. Generation, validation, the deterministic checks, archived tokenizer replay and scoring use the standard library. There is no model adapter in this CLI. No assets, network or credentials are required.

[Design and limitations](phase4a1-corrections.md) · [Frozen v1 replay](phase4a1-replay.md) · [CLI](../readiness_bench/phase4a1/v2/__main__.py)

## Rebuild in a new directory

The commands below are for a local shell. The build occupies about 200 MiB after generation. Creation and review commands refuse to overwrite their destinations. The example uses a new directory under the ignored `runs` tree for each execution.

```sh
set -e
mkdir -p runs
dest=$(mktemp -d runs/recheck-4a1-v2.XXXXXX)
proof=docs/phase4a1-evidence/v2
module=readiness_bench.phase4a1.v2
python3 -m "$module" create "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m "$module" verify "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m "$module" guards "$dest/panel" | cmp - "$proof/guards.json"
python3 -m "$module" screen "$dest/panel" | cmp - "$proof/screen.json"
python3 -m "$module" budget "$dest/panel" | cmp - "$proof/budget.json"
python3 -m "$module" inspect "$dest/panel" "$dest/inspect.html" | cmp - "$proof/inspection.json"
python3 -m "$module" worksheets "$dest/panel" "$dest/blind" | cmp - "$proof/forms.json"
python3 -m unittest -v
```

Successful comparisons are silent. The original local v2 coordinator packet is under `runs/phase4a1-v2/review/`. Rebuild on other machines. Only the small reports and the pinned tokenizer counts are tracked. The [manifest](phase4a1-evidence/v2/manifest.json) binds all files generated in the panel. Every load checks those digests. Verification regenerates every declared byte. Pins check consistency, without authenticating a respondent or protecting confidentiality.

| File in the generated panel | Purpose |
|---|---|
| `prompts.jsonl` | Unique opaque request ID and literal prompt. Only prompt text is suitable for a future model input. |
| `private/key.jsonl` | Expected answer, admitted worlds, governing authority and condition labels |
| `private/physical.jsonl` | Physical line for each event, delayed and exchanged allocations, day and notice design |
| `private/inventory.jsonl` | Canonical evidence by digest, including diagnostic changes to boundary readings |
| `private/contrasts.jsonl` | Paired identifiers, intervention, sensitivity, site, task, view and guidance |
| `manifest.json` | Version, configuration, file digests and generation checks |

The physical file records the base events. The twelve hand cases modify eligibility or quantities on those histories. Their exact observations are in the private inventories. The `worlds` records carry the higher-intensity line. The key's `expected` field reflects the direction in the actual question.

## Reproduce the original failure

The `predecessor` subcommand expects a **v1** directory. Use the existing frozen v1 panel or create a fresh copy. The v1 manifest, forms, inspector and CLI retain their historical behavior, including the original display defect in the answer-bearing inspector. Use the v2 inspector for current review.

```sh
python3 -m readiness_bench.phase4a1 create "$dest/v1" | cmp - docs/phase4a1-evidence/manifest.json
python3 -m "$module" predecessor "$dest/v1" | cmp - "$proof/predecessor.json"
```

The [omission procedure](../readiness_bench/phase4a1/v2/guards.py) receives the unlabelled windows and retains only unexpired notices, disregarding their starts. Predictions are scored after computing them. The separate v2 guards cover incorrect joins, notice timing and priority, faulty arithmetic, constant choices and option order. Changed pairs must expose the designated failure under each relevant guidance and representation. Stable cases retain separate counts.

## Review a single prompt

```sh
python3 -c 'import json,sys; print(json.loads(sys.stdin.readline())["prompt"])' < "$dest/panel/prompts.jsonl" > "$dest/one.txt"
python3 -m "$module" resolve "$dest/one.txt"
```

The resolver displays coordinator-only reference information. To inspect pairs, open `inspect.html` locally. Amber marks entire lines absent on the other side. Reordered lines stay unmarked. Reveal answers after reading the two examples. Rates under the answers are rounded for display only. [Recommended order](phase4a1-corrections.md#suggested-reading-order).

## Keep volunteers blinded

The coordinator material, repository, this guide and the answer keys are unsuitable for blinded readers. The [form allocation](phase4a1-evidence/v2/forms.json) lists seven pairs of files. Each pair has identical items in the same order with two distinct return codes. A reader gets one standalone file from `blind/`. The seven unrelated factories in each form are disjoint from all 24 coordinator examples. Each rotation covers the seven views. The small sample supports clarity feedback only.

The first two slots are `review-53131BE8FD.html` and `review-C955C3A49D.html`. Use a separate consenting reader for each file and a personal channel independent of work. The form asks for one short response or explicit skip and one clarity selection per item. A calculator and paper are allowed. JavaScript is needed for local saving. The form makes no automatic submission. Ask readers to omit identifying information and keep any returns private. No files have been distributed.

For consented JSON returns, use the actual paths in place of these examples.

```sh
python3 -m "$module" review "$dest/panel" "$dest/first.json" "$dest/second.json"
```

The reviewer rejects duplicate slots, unknown codes and incomplete exports. Examine every disagreement, skipped item, invalid response, concern and unexpected answer. A valid return code alone cannot establish that two readers worked independently.

## Offline scoring

```sh
python3 -m "$module" score "$dest/panel" "$dest/responses.jsonl" > "$dest/report.json"
```

A response row contains `id` and exactly one of `response` or `error`. A metric response is a string containing a JSON array with six entries. The last two can be `null`. Record a nonempty error string for a failed request. Preserve the source label for synthetic responses such as `MOCK/oracle`. The test suite checks all-correct synthetic input, damaged responses and partial coverage. None are model evidence.

The report separates base states from interventions and diagnostic tasks. Read `pairs` by task, view, guidance, intervention and changed or stable target. Each entry counts scheduled pairs, both correct, both valid, identical valid replies, outcomes by side, distinct factories and factories with every pair in the stratum correct. A factory can appear in both sensitivity groups. A reused response can affect multiple links. Use the original response counts for overall failures. For a future statistical comparison resample whole factories, keeping all views, interventions and models together. The 61,320 texts are repeated presentations of 96 factories.

## Optional tokenizer replication

The normal `budget` command replays archived measurements. The original local counts were generated using only the already-installed tokenizer library and the three local tokenizer JSON files. The standalone script checks their digests and software version, records input token counts and evidence positions, and rejects truncation. No model weights are used. With those existing files only, the following reproduces the receipt.

```sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a/measure.py "$dest/panel/prompts.jsonl" "$dest/measured.json" --4b runs/phase3a/assets/model/tokenizer.json --14b runs/phase3b/large/model/tokenizer.json --gemma runs/phase3e/model/tokenizer.json
cmp "$dest/measured.json" "$proof/receipts.json"
python3 -m "$module" budget "$dest/panel" --receipt "$dest/measured.json" | cmp - "$proof/budget.json"
```

The three snapshots cover 183,960 wrapped inputs. The budget check enforces equal lengths within the linked pairs and matched guidance settings. Between-view length and position remain different.

## Local preservation check

The local pre-change snapshot covered 1,603 existing run and review files, including 21 ledgers and the 637 previously pinned files. The comparison uses SHA-256 and excludes the new `runs/phase4a1-v2/` directory, model assets, virtual environments, caches, browser profiles, symlinks and system metadata. The history snapshot is machine-specific. The archived reports, previous panel checks and tests above can be reproduced without that snapshot.
