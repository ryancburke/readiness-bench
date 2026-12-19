# Phase 4A.1c · Offline replay and review

Use Bash or Zsh in the repository root with Python 3.12 or newer. The main workflow uses the standard library, SQLite and checked-in evidence. No model, network connection or sign-in is needed. The 4A.1c panel alone occupies about 620 MiB. Allow space for the two historical copies and several GiB of working memory. Run the commands sequentially. The builds and full stop check take several minutes.

[What changed and why](phase4a1c-results.md) · [Closure criteria](phase4a1c-stop.md) · [CLI](../readiness_bench/phase4a1c/__main__.py) · [Archived evidence](phase4a1c-evidence/)

## Rebuild in an empty location

```sh
set -e
set -o pipefail
mkdir -p runs
dest=$(mktemp -d runs/recheck-4a1c.XXXXXX)
proof=docs/phase4a1c-evidence
module=readiness_bench.phase4a1c
python3 -m readiness_bench.phase4a1.v2 create "$dest/v2" | cmp - docs/phase4a1-evidence/v2/manifest.json
python3 -m readiness_bench.phase4a1b create "$dest/previous" | cmp - docs/phase4a1b-evidence/manifest.json
python3 -m "$module" create "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m "$module" stop "$dest/panel" "$dest/previous" "$dest/v2" | cmp - "$proof/stop.json"
python3 -m "$module" inspect "$dest/panel" "$dest/inspect.html" | cmp - "$proof/inspection.json"
python3 -m "$module" worksheets "$dest/panel" "$dest/blind" | cmp - "$proof/forms.json"
printf 'Review files in %s\n' "$dest"
python3 -m unittest -v
```

Successful comparisons are silent. Creation and review commands refuse to overwrite existing destinations. The original local copy is at `runs/phase4a1c/review/inspect.html` with `panel/` and `blind/` alongside. These directories are ignored by Git. The reference reports and token measurements are versioned.

`stop` regenerates the revised panel, validates the historical inputs against their pins, reruns the two-meter regression and checks all 32 earlier procedures. It matches all predecessor keys and links under version-specific IDs and checks the four new procedures. It also reproduces the earlier baseline cue screen, validates tokenizer receipts and regenerates the coordinator and reader files temporarily. A mismatch fails the command. The only successful decision is `stop_for_review`. The physical history comparison and a clean local archive replay are separate engineering checks.

## Reproduce one check at a time

```sh
python3 -m "$module" verify "$dest/panel" | cmp - "$proof/manifest.json"
python3 -m "$module" predecessor "$dest/panel" "$dest/previous" | cmp - "$proof/predecessor.json"
python3 -m "$module" guards "$dest/panel" | cmp - "$proof/guards.json"
python3 -m "$module" screen "$dest/panel" | cmp - docs/phase4a1b-evidence/screen.json
python3 -m "$module" budget "$dest/panel" | cmp - "$proof/budget.json"
```

The baseline cue screen intentionally uses the original eight-state subset, whose public texts are unchanged. The new structural evidence is in `guards.json`. Its `pairs_per_view_and_guidance` entries are identical across the checked representations and guidance settings. Each row describes a single stratum. A counter omitted from the JSON has zero occurrences. The `errors_by_method` totals cover the entire block. Compare changed and stable actions separately. For any future statistical work match models within each factory.

| File in the generated panel | Purpose |
|---|---|
| `prompts.jsonl` | Opaque ID and public text. Only the text belongs in any future model context. |
| `private/key.jsonl` | Authority, permitted worlds, expected answer and condition metadata |
| `private/contrasts.jsonl` | Linked IDs, comparison type, sensitivity and experimental unit |
| `private/physical.jsonl` | Underlying events and physical lines for the original and revised meter histories |
| `private/inventory.jsonl` | Canonical evidence for all conditions including the hand-built numerical probes |
| `manifest.json` | Design, panel digests, task counts and design checks |

The key's `state` identifies the originating condition. For an edited case use `authority` and `worlds` to see which rules actually govern. The private physical events carry the original quantities. Numerical fixtures use the altered quantities in the inventory. To independently resolve a single text, save the unmodified UTF-8 prompt without HTML, JSON envelope, answer or metadata.

```sh
python3 -m "$module" resolve "$dest/one.txt"
```

## Keep the coordinator and reader copies separate

The coordinator HTML contains answers under expandable sections. The results guide, repository, receipts and coordinator page are unsuitable for blinded readers. [Form allocation](phase4a1c-evidence/forms.json) lists seven pairs, each containing two files with the same seven items and separate return codes. Each form contains all seven views on seven different factories, disjoint from the coordinator examples. These factories come from the same exposed development pool. Avoid prior exposure to answers or to other versions of the same cases.

If volunteers opt in, use independent readers and personal channels separate from work. Give each reader one standalone HTML file from `blind/`. The first matching slots are `review-0D9A76DCE6.html` and `review-A9EE39DDBC.html`. A calculator and paper are allowed. Answers, explicit skips and clarity flags save locally with JavaScript. No answers are sent automatically. Ask readers to omit identifying information and keep any returns private. No files have been distributed.

For consented JSON exports use the actual paths in place of these examples.

```sh
python3 -m "$module" review "$dest/panel" "$dest/first.json" "$dest/second.json"
```

The checker rejects unknown codes, duplicates and incomplete exports. Inspect missing readers, skipped answers, malformed answers, unexpected choices and disagreements separately. This small exercise can identify unclear wording. The codes cannot establish independent participation.

## Offline scoring

Supply a separate UTF-8 JSONL file with an `id` and either a `response` string or a nonempty `error` string on each row. Metric answers are strings encoding JSON arrays of six elements. Use a single provenance label, including `MOCK/oracle` for synthetic reference responses. Duplicate or unknown IDs and malformed envelopes are rejected. Missing, invalid and failed responses stay in the scheduled denominator.

```sh
python3 -m "$module" score "$dest/panel" "$dest/responses.jsonl" > "$dest/report.json"
```

Examine `eight_state_baseline_only`, `structural_factories`, `pairs` and the issue lists for each block. The structural factory check requires correct actions at every endpoint in the defined structural comparisons. Separate authority, threshold and metric scores localise faults. Paired tables include side-specific errors, joint correctness and distinct factories with all pairs correct. One incorrect response can affect several comparisons. Count request failures on the original schedule.

## Optional replication of tokenizer counts

The ordinary workflow validates the archived counts. If the matching local tokenizer library and three existing tokenizer files are already available, the following independently regenerates 510,552 length measurements. The script checks the previous tokenizer identities and package version. It reads no weights.

```sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a/measure.py "$dest/panel/prompts.jsonl" "$dest/measured.json" --runs 8 --4b runs/phase3a/assets/model/tokenizer.json --14b runs/phase3b/large/model/tokenizer.json --gemma runs/phase3e/model/tokenizer.json
cmp "$dest/measured.json" "$proof/receipts.json"
python3 -m "$module" budget "$dest/panel" --receipt "$dest/measured.json" | cmp - "$proof/budget.json"
```

## Verification record

- Python 3.15.3 passed all 256 tests with `python3 -m unittest -v`. The eight new tests include independent reconstruction of physical allocations and policy combinations, threshold arithmetic, rejection checks, incomplete scoring inputs, token receipts and the HTML files.
- A local synthetic `MOCK/oracle` CLI replay exercised all 170,184 records and 197,568 comparisons. A simulated worksheet retained all seven skips. Both were checks of the software only.
- The separate public-text reader from the previous technical review recovered every authority, admitted world and answer in the expanded panel. Its combined shortcut independently matched the four task error totals, getting 134,715 of 170,184 individual replies and both sides of 139,930 of 197,568 links correct. This supplementary reader is local to the review workspace. The versioned omission implementations and comparison checks are in the package.
- The previous critique reproduced byte for byte. All 1,715 existing run and review files in the local pre-change snapshot matched, including 21 ledgers and the 637 earlier pinned files. This comparison excludes the new `runs/phase4a1c/` folder, model and environment files, caches, browser profiles, symlinks and system metadata.
- All 48 displayed examples and answers and all worksheet digests were checked programmatically. Human review of clarity, visual layout and browser export remains pending.
- A clean archive of the implementation and evidence at `27ceaa0` under Python 3.12.12 with `-E -S -B` reproduced the v2, 4A.1b and 4A.1c manifests, the full stopping receipt and the coordinator and worksheet receipts byte for byte.
