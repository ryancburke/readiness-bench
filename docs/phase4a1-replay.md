# Phase 4A.1 · Local replay and independent review

Use Python 3.11+ with SQLite. The main CLI uses only the standard library. The package has no inference or network interface. [Instrument and limitations](phase4a1-validity.md) · [Earlier panel](phase4a-replay.md)

## Rebuild in a new directory

Run these commands from the repository root in a shell with `pipefail`. The panel and review files are created exclusively. Existing copies remain intact.

```sh
set -eo pipefail
mkdir -p runs
dest=$(mktemp -d runs/review-4a1.XXXXXX)
proof=docs/phase4a1-evidence
echo "$dest"
python3 -m unittest -v
python3 -m readiness_bench.phase4a1 create "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m readiness_bench.phase4a1 verify "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m readiness_bench.phase4a1 screen "$dest/panel" | cmp - "$proof/screen.json"
python3 -m readiness_bench.phase4a1 budget "$dest/panel" | cmp - "$proof/budget.json"
python3 -m readiness_bench.phase4a1 inspect "$dest/panel" "$dest/inspect.html" | cmp - "$proof/inspection.json"
python3 -m readiness_bench.phase4a1 worksheets "$dest/panel" "$dest/volunteers" | cmp - "$proof/forms.json"
```

A successful `cmp` is silent. The initial local review copy is in `runs/phase4a1/review/`. The directory is ignored by Git. The archived [manifest](phase4a1-evidence/manifest.json) and [receipt file](phase4a1-evidence/receipts.json) are pinned by SHA-256 inside the new package. Verification regenerates every declared file. Analysis commands validate the digests before loading data. Integrity checks do not provide secrecy or prove who produced a response.

| File relative to the generated panel | Contents |
|---|---|
| `prompts.jsonl` | Shuffled ID and prompt string only. The prompt string is the sole public input. |
| `private/key.jsonl` | ID, physical factory, presentation, task, expected response, authority, inventory and admissible totals |
| `private/physical.jsonl` | Base physical observations and line allocations before and after the date intervention |
| `private/inventory.jsonl` | Canonical evidence by digest, including changed boundary fixtures |
| `private/contrasts.jsonl` | Two ID references per matched comparison and whether the correct response changes |
| `manifest.json` | Design, checksums, pairing counts, selection checks and deterministic diagnostics |

The base source file covers the 96 original event sets. The [12 hand cases](../readiness_bench/phase4a1/cases.py) modify production amounts or eligibility on those histories. Their exact observations are in the private inventories. All `worlds` fields use the higher line as the canonical winner even on the lower-direction control. The `expected` response reflects the question actually asked.

### Validate the predecessor and the recorded faults

Use a fresh v2 build or substitute an existing verified v2 panel for `"$dest/v2"` in the last two commands.

```sh
python3 -m readiness_bench.phase4a create "$dest/v2" | cmp - docs/phase4a-evidence/v2/manifest.json
python3 -m readiness_bench.phase4a verify "$dest/v2" | cmp - docs/phase4a-evidence/v2/manifest.json
python3 -m readiness_bench.phase4a1 predecessor "$dest/v2" | cmp - "$proof/predecessor.json"
```

The predecessor check reproduces the v2 base-case failures once per site and state. It uses the original L5 goal-only prompt strings. Model behaviour is outside this check.

### Resolve a single public input

```sh
python3 -c 'import json,sys; print(json.loads(sys.stdin.readline())["prompt"])' < "$dest/panel/prompts.jsonl" > "$dest/one.txt"
python3 -m readiness_bench.phase4a1 resolve "$dest/one.txt"
```

The result contains coordinator-only reference information. The resolver accepts the bounded published grammar. Damaged inputs, ambiguous metric requests and unrankable strict comparisons are rejected. This is separate from a warranted INSUFFICIENT response.

## Review workflow

Open the generated `inspect.html` locally. It contains answer keys, with 12 paired examples and hidden answer sections. Start with factory 25. Check both group notices, then change the parent. Repeat on the stable factory and compare activating an override with introducing a conflict. In the numerical examples, use the unrounded ratios before revealing the answer. Amber marks lines absent from the other side. Identical lines moved to a different position are unmarked.

**Do not send the inspector, the repository or this guide to a blinded reader.** The volunteer files are separate, self-contained HTML. The [allocation list](phase4a1-evidence/forms.json) pairs two slots with matching content. One reader gets one file, with seven unrelated factories and seven views. Each of seven rotations presents each underlying case in a different view. The sample includes a shifted date, missing and conflicting evidence, a metric and a near-boundary comparison. The rotations check clarity and are too small to rank views.

For the first two independent readers, the matching filenames are `review-D1E44BA9EE.html` and `review-DC1BA0D8A8.html`. Use different slots for each person. Participation is voluntary. Use a personal channel agreed with the reader and avoid workplace accounts or materials. No recruitment or sharing is automatic. Do not recruit anyone who has seen the answers for this packet.

Each form requests a short response in the format shown or an explicit skip, plus a clarity selection. A calculator and paper are allowed. The file records no identity or timing. Entering personal details in the answer field could still disclose them. The file and return channel can identify a slot, so keep returns private. JavaScript is needed for local saving. The final button creates a JSON download. No response is sent automatically.

After receiving actual consented exports, store them outside version control and use the originals.

```sh
python3 -m readiness_bench.phase4a1 review "$dest/panel" \
  "$dest/returns/responses-D1E44BA9EE.json" \
  "$dest/returns/responses-DC1BA0D8A8.json"
```

The command accepts partial sets of complete forms. A malformed answer is counted separately from a skip. Duplicates, unknown codes and incomplete arrays are rejected. Compare disagreements, missed items, skips and flags with the key. A pair of valid exports cannot establish independent authorship. Positive human feedback would address comprehension only. There is no automatic transition to inference.

## Offline response scoring

`python3 -m readiness_bench.phase4a1 score "$dest/panel" path/to/records.jsonl` reads a separate response ledger in the [existing format](../readiness_bench/responses.py). Each line contains a scheduled `id` and either a `response` string or a nonempty `error` string. Give the six-entry metric array as JSON inside the response string. Duplicate IDs or fields, mixed provenance and foreign IDs fail closed. Explicitly label any software self-test with an allowed MOCK source. No responses ship inside the panel.

Scoring preserves every scheduled row. Blank or ill-formed labels are invalid. An absent row is missing. A recorded error is failed. Only the exact action or diagnostic response passes. The rate and totals checks and the ranking and band checks are also reported separately. Outcome counts are sparse. A missing error category in a group means zero observed instances. Paired comparisons report scheduled, both valid, identical replies and both correct. Always use the scheduled denominator for primary success. The per-factory section separates reversal and stable sites and reports failures on any state. A pair or a repeated rendering is not an independent trial.

## Optional native tokenizer replay

The archived receipts suffice for ordinary verification. On the original Mac the following optional command uses only the three previously authenticated tokenizer JSON snapshots and the installed tokenizer library. It does not open weights. It checks hashes and library identity, uses each known chat envelope, requires exact decoding and records input lengths and evidence positions.

```sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a/measure.py \
  "$dest/panel/prompts.jsonl" "$dest/receipts.json" \
  --4b runs/phase3a/assets/model/tokenizer.json \
  --14b runs/phase3b/large/model/tokenizer.json \
  --gemma runs/phase3e/model/tokenizer.json
cmp "$dest/receipts.json" "$proof/receipts.json"
python3 -m readiness_bench.phase4a1 budget "$dest/panel" --receipt "$dest/receipts.json" | cmp - "$proof/budget.json"
```

At handoff, the full 230-test suite passed on Python 3.15.3 and 3.12.12. A clean archive reproduced the panel, screen, budget, 12-pair inspector and 14 worksheets. The forms were checked by parsing their markup, checking script syntax and evaluating synthetic exports. The local-file browser preview was unavailable. Visual layout, actual browser downloads and independent reader responses remain unverified.

The local history check compared 1,149 earlier files by SHA-256, including 21 ledgers and the 637 files in the prior preservation record. All matched. This check covers earlier run outputs and review files. It excludes model assets, virtual environments, browser profiles, caches, symlinks, system files and the new Phase 4A.1 working directory. Earlier tracked implementation and evidence files are unchanged from the parent commit `32aeca7`.
