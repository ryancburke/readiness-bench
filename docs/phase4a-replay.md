# Phase 4A · Offline replay and review

The current development build is `phase4a-v2` at `556d7c7`.
Use Python 3.11+ with SQLite. The main CLI uses only the standard
library. It has no model or network interface. Use a fresh directory
from the repository root. Generation of synthetic cases and forms
refuses to overwrite existing files.

## Rebuild and compare

```sh
python3 -m unittest -v
mkdir -p runs
dest=$(mktemp -d runs/review-4a.XXXXXX)
proof=docs/phase4a-evidence/v2
echo "$dest"
python3 -m readiness_bench.phase4a create "$dest/panel" > "$dest/created.json"
python3 -m readiness_bench.phase4a verify "$dest/panel" > "$dest/verified.json"
cmp "$dest/created.json" "$proof/manifest.json"
cmp "$dest/verified.json" "$proof/manifest.json"
python3 -m readiness_bench.phase4a budget "$dest/panel" > "$dest/budget.json"
cmp "$dest/budget.json" "$proof/budget.json"
python3 -m readiness_bench.phase4a inspect "$dest/panel" "$dest/inspect.html"
python3 -m readiness_bench.phase4a worksheets "$dest/panel" "$dest/volunteers" > "$dest/pairs.json"
cmp "$dest/pairs.json" "$proof/forms.json"
```

Successful `cmp` commands produce no output. Open `inspect.html` locally
for a private side-by-side comparison. **It contains answers.** The
separate `volunteers` folder contains only blinded forms. The
[review guide](phase4a-review.md) explains how to allocate them.

| Artifact | Boundary |
|---|---|
| `panel/prompts.jsonl` | Opaque ID and public text only. Each is a development example. |
| `panel/private/source.jsonl` | Original per-rule integer totals and choices from events before conversion to meters |
| `panel/private/inventory.jsonl` | Canonical sorted assertions, one inventory per distinct semantic evidence set |
| `panel/private/key.jsonl` | Aligned site, state, representation, guidance, control variant, inventory ID, possible worlds and action |
| `panel/manifest.json` | Design, audit counts, hand checks, shortcut diagnostics and file hashes |
| `inspect.html` | Coordinator only, includes exact prompts, keys, world totals and native token lengths |
| `volunteers/review-*.html` | One self-contained offline worksheet per reader slot, without keys or scores |
| `pairs.json` | Coordinator-only pairs and expected file hashes |

The [design](../readiness_bench/phase4a/design.json) uses development
seed 41001 with separate deterministic streams for event sampling,
placement, policies, profiles, order and review. IDs bind version and
prompt bytes. The [manifest digest](../readiness_bench/phase4a/manifest.sha256)
pins the four generated data files through the manifest. The same row
index connects ID, public text, key and recorded lengths. A hash checks
reproducibility against committed files. It offers no secrecy from a
person with repository access.

## Check a single visible decision

The following extracts just the first prompt. The resolver accepts
the bounded public grammar without a key, site or panel.

```sh
python3 -c 'import json,sys; print(json.loads(sys.stdin.readline())["prompt"])' < "$dest/panel/prompts.jsonl" > "$dest/one.txt"
python3 -m readiness_bench.phase4a resolve "$dest/one.txt"
```

The output is evaluator-only. It reports the supported action and
integer totals in each possible world. It cannot safely interpret
arbitrary natural-language descriptions or incomplete data outside
the finite contract. A changed input is a new scenario.

## Check volunteer returns

Only after a voluntary return, pass paths to one or more original
exported JSON files. Keep them private and outside version control.
For example, after receiving the two files for pair 1 under `returns`,
run the following from the repository root.

```sh
python3 -m readiness_bench.phase4a review "$dest/panel" \
  "$dest/returns/responses-156DBC6683.json" \
  "$dest/returns/responses-E348BCA99D.json"
```

This reports missing slots, disagreements and flagged items for human
adjudication. It cannot authorise inference or certify authorship.
Only synthetic test responses were used to exercise this command.

## Optional tokenizer-only reproduction

The `budget` command above replays the [archived measurements](phase4a-evidence/v2/receipts.json).
To remeasure on the original Mac, use the existing `tokenizers` 0.22.2
environment and local JSON files. The script checks the hashes against
the earlier Phase 3F worker manifests. It never loads weights, invokes
a model or fetches a tokenizer. No installation is needed for ordinary
replay.

```sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a/measure.py \
  "$dest/panel/prompts.jsonl" "$dest/receipts.json" \
  --4b runs/phase3a/assets/model/tokenizer.json \
  --14b runs/phase3b/large/model/tokenizer.json \
  --gemma runs/phase3e/model/tokenizer.json
cmp "$dest/receipts.json" "$proof/receipts.json"
python3 -m readiness_bench.phase4a budget "$dest/panel" --receipt "$dest/receipts.json" > "$dest/recount.json"
cmp "$dest/recount.json" "$proof/budget.json"
```

Each receipt row contains the full native input length, zero-based
first-run position, first-notice position and last-notice start.
The script reconstructs each original native chat envelope and checks
exact round trips with no padding or truncation. A separate digest binds
the ordered token stream to public IDs. Standard-library replay verifies
receipt integrity and reconstructs the pairing and aggregate report.
Only remeasurement independently checks tokenization.

## History

The first 48-factory prototype's arithmetic shortcut counts are retained in
[initial-shortcuts.json](phase4a-evidence/initial-shortcuts.json).
The rebalanced 48-site v1 draft at `d65a458` remains available with its
[original manifest](phase4a-evidence/manifest.json). The current CLI
intentionally rejects those manifests and form codes. Version 2 preserves
all 4,032 earlier prompt texts and adds the complementary development
block. The original factory numbers 1–48 remain available for reproducing
the conflict shortcut. Use the complete v2 panel for current review.
See [the instrument report](phase4a-instrument.md) for what changed.
