# Phase 4A.1b · Reproduce the offline review

Run from the repository root in Bash or Zsh. Python 3.12 and 3.15 were tested. The standard library and files in Git suffice for reconstruction, verification, tokenizer receipt replay, review forms and offline scoring. There is no inference command. The new panel uses about 284 MiB, plus space for a separate rebuild of v2. Use a fresh destination every time.

[Results and worked examples](phase4a1b-results.md) · [Pre-generation stopping rule](phase4a1b-stop.md) · [Versioned entry point](../readiness_bench/phase4a1b/__main__.py)

## Rebuild and compare

```sh
set -e
set -o pipefail
mkdir -p runs
dest=$(mktemp -d runs/recheck-4a1b.XXXXXX)
proof=docs/phase4a1b-evidence
module=readiness_bench.phase4a1b
python3 -m readiness_bench.phase4a1.v2 create "$dest/v2" | cmp - docs/phase4a1-evidence/v2/manifest.json
python3 -m "$module" create "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m "$module" stop "$dest/panel" "$dest/v2" | cmp - "$proof/stop.json"
python3 -m "$module" inspect "$dest/panel" "$dest/inspect.html" | cmp - "$proof/inspection.json"
python3 -m "$module" worksheets "$dest/panel" "$dest/blind" | cmp - "$proof/forms.json"
printf 'Review files in %s\n' "$dest"
python3 -m unittest -v
```

Successful comparisons are silent. Creation refuses to replace an existing destination. The first local coordinator copy is at `runs/phase4a1b/review/inspect.html` with its panel and blank worksheets alongside it. The generated inputs and answer material stay in ignored directories. The small reports and the three tokenizer measurements are tracked in [the evidence directory](phase4a1b-evidence/).

The `stop` command rebuilds and compares the 4A.1b panel, loads the pinned v2 material, reruns the original failure and new diagnostics, checks token counts, and regenerates the HTML and worksheets in temporary storage. A failed gate raises an error. Compare the output against [the recorded decision](phase4a1b-evidence/stop.json). A match returns `stop_for_review` with human review pending, zero model calls and no approval for inference. A clean local archive replay and preservation of machine-specific history are separate checks.

## Isolate an individual check

```sh
python3 -m "$module" verify "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m "$module" predecessor "$dest/v2" | cmp - "$proof/predecessor.json"
python3 -m "$module" guards "$dest/panel" | cmp - "$proof/guards.json"
python3 -m "$module" screen "$dest/panel" | cmp - "$proof/screen.json"
python3 -m "$module" budget "$dest/panel" | cmp - "$proof/budget.json"
```

`predecessor` takes the old **v2** panel. The other individual checks take **4A.1b**. Each version retains its own manifest, grammar and CLI. To solve one text without private files, save the literal prompt as UTF-8 in `one.txt` without HTML or the JSON envelope. The resolver prints the task, governing authority, admitted totals and answer.

```sh
python3 -m "$module" resolve "$dest/one.txt"
```

| Generated file | Use |
|---|---|
| `prompts.jsonl` | Opaque ID and literal prompt. Only the prompt text belongs in any future model context. |
| `private/key.jsonl` | Expected answers, authority, permitted worlds and experimental conditions |
| `private/contrasts.jsonl` | Matched pair IDs, change type, target sensitivity, task, site, representation and guidance |
| `private/physical.jsonl` | Base events and physical allocations under the transfer, ID and line edits |
| `private/inventory.jsonl` | Evidence inventories, including modified numerical boundary fixtures |
| `manifest.json` | Design, digests and panel checks |

These are synthetic records. Hashes detect inconsistent artifacts. They cannot authenticate a reader or protect answer keys from someone with access to the repository.

## Review and scoring

The coordinator HTML includes solutions. Keep the HTML, repository, results guide, keys and receipts away from blinded volunteers. [Form allocation](phase4a1b-evidence/forms.json) lists seven pairs of files. Each pair uses two codes for the same seven items in the same order. Across rotations, each of seven factories appears once per view. The factories are disjoint from all 24 coordinator examples. This is a small clarity exercise.

If volunteers opt in, give each person **one** file from `blind/` through a personal channel independent of work. The first two matching slots are `review-1ACFB40844.html` and `review-AAF269F9FD.html`. Use different readers for each slot. Readers can use paper and a calculator. Each item takes an answer or skip plus a clarity selection. Local export needs JavaScript. No answers are sent automatically. Ask readers to omit identifying information and keep any returns private. No files have been distributed.

For consented returns, substitute the actual local paths below. The checker rejects duplicate codes, unknown forms and incomplete exports. Inspect missing returns, skips, invalid answers, clarity concerns and disagreements separately. A pair of valid codes cannot prove reader independence.

```sh
python3 -m "$module" review "$dest/panel" "$dest/first.json" "$dest/second.json"
```

Offline scoring accepts a separate JSONL file with an `id` and either `response` or a nonempty `error` string per row. A metric reply is a string encoding a six-element JSON array. Rates may be `null`. Keep the same `source` throughout, including `MOCK/oracle` for a synthetic reference replay. Missing requests, malformed replies and failures count against the schedule. Duplicate IDs, unknown IDs and malformed envelopes are rejected.

```sh
python3 -m "$module" score "$dest/panel" "$dest/responses.jsonl" > "$dest/report.json"
```

Read each generator's `eight_state_baseline_only` alongside `structural_factories`. The latter requires all endpoints of the additional action contrasts and transfer pairs for each factory, view and guidance. The `pairs` breakdown separates changed and stable comparisons by task and intervention, with both-correct counts and errors per side. One reply can appear in several pairs. Count request failures on the original schedule. Keep the paired factory as the unit for any later comparison.

## Optional tokenizer replication

The default budget check reads the committed, digest-checked counts. Only if the existing local tokenizer environment and three matching JSON files are present, regenerate the measurements with the following commands. The measurement script verifies the local files and library version against previously recorded identities. It uses no model weights.

```sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a/measure.py "$dest/panel/prompts.jsonl" "$dest/measured.json" --runs 8 --4b runs/phase3a/assets/model/tokenizer.json --14b runs/phase3b/large/model/tokenizer.json --gemma runs/phase3e/model/tokenizer.json
cmp "$dest/measured.json" "$proof/receipts.json"
python3 -m "$module" budget "$dest/panel" --receipt "$dest/measured.json" | cmp - "$proof/budget.json"
```

## Local verification record

- Python 3.15.3 and 3.12.12 each passed 248 tests. The new CLI also processed a synthetic answer replay and a simulated seven-skip worksheet. These are software checks only.
- An isolated Git archive of the code and evidence at `f320624` reproduced both manifests, the stopping receipt, the coordinator HTML checksum and the worksheet checksums with Python 3.12 using `-E -S -B`. The 48 HTML prompts and answers were extracted and validated programmatically. Visual layout and browser export still need a human check.
- The previous v2 critique reproduced byte for byte. The pre-change SHA-256 snapshot covers 1,658 historical run and review files including 21 ledgers and 637 earlier pinned files. All matched. This machine-specific comparison excludes the new `runs/phase4a1b/` tree, model assets, virtual environments, caches, browser profiles, symlinks and system metadata. Previous reports remain in their original locations.
