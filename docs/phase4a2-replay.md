# Phase 4A.2 · Offline design replay

From the repository root, use Python 3.12 or later with standard library SQLite. There is no model runner in this package. The default commands use checked-in local tokenizer receipts. Keep the 33 MiB output folder private. It contains reference answers.

[Design and example tour](phase4a2-design.md) · [Analysis](phase4a2-analysis.md) · [Reader separation](phase4a2-readers.md) · [Decision](phase4a2-evidence/decision.json)

## Generate and verify in a new directory

```sh
set -e
set -o pipefail
mkdir -p runs
tmp=$(mktemp -d runs/recheck-4a2.XXXXXX)
dest="$tmp/review"
mod=readiness_bench.phase4a2
proof=docs/phase4a2-evidence
python3 -B -m "$mod" create "$dest" | cmp - "$proof/decision.json"
python3 -B -m "$mod" verify "$dest" | cmp - "$proof/decision.json"
python3 -B -m "$mod" review
python3 -B -m unittest -v tests.test_phase4a2
python3 -m unittest -v
printf 'Coordinator copy %s\n' "$dest/inspect.html"
```

The two comparisons are silent on success. Creation refuses an existing destination. Verification rebuilds the panel, rereads the archived measurements, checks the schedule and all proposed statistical and cost examples, and regenerates the coordinator and reader files temporarily. The only successful outcome is `stop_for_design_review`. The current local copy is `runs/phase4a2/review/`.

| Path | Contents |
|---|---|
| `inspect.html` | Coordinator only. Choose one of eight factories and 12 comparisons, or independently select views, guidance and variants. Answers are embedded. |
| `blind/` | Fourteen standalone HTML files. Give only a single file to each consenting reader. |
| `panel/prompts.jsonl` | Public text and opaque ID. Only the exact prompt would ever belong in a fresh model context. |
| `panel/private/key.jsonl` | One answer per scheduled request, policy, admitted totals, factory, intervention and case metadata. State is the originating state. Actual authority can change under intervention. |
| `panel/private/physical.jsonl` | Pre-intervention event tickets and physical lines. A disputed measurement's two candidate values appear in its public statement and permitted totals. |
| `panel/manifest.json` | Design, predecessor and file digests. The inventory fingerprint covers normalised source facts and membership intervals under the versioned schema. For repair records the fingerprint binds the full altered text. |

To check one saved UTF-8 prompt, use `python3 -B -m readiness_bench.phase4a2 resolve path/to/prompt.txt`. A prompt comprises one public string without JSON, key or metadata. This finite parser is for this study's format only. It also checks proposed service output against the source before resolving an action.

To review consented returns, place them outside the versioned tree and use the actual filenames in place of these examples.

```sh
python3 -B -m readiness_bench.phase4a2 review runs/returns/one.json runs/returns/two.json
```

No arguments reports all reader slots as outstanding. A clean parser result cannot establish independence or replace human adjudication. Keep original returns and any identifiable feedback private.

## Optional predecessor replay

The ordinary design replay checks the pinned predecessor manifest and stopping record. To rerun the previous stop and the 192 edited cases, supply the existing 4A.1c, 4A.1b and v2 panels. The [earlier replay guide](phase4a1c-replay.md) explains how to rebuild them elsewhere.

```sh
prior=runs/phase4a1c/review/panel
python3 -B -m readiness_bench.phase4a1c stop "$prior" runs/phase4a1b/review/panel runs/phase4a1-v2/review/panel | cmp - docs/phase4a1c-evidence/stop.json
python3 -B -m readiness_bench.phase4a2 predecessor "$prior" | cmp - docs/phase4a2-evidence/closure.json
```

The latter checks every old public case for the omitted combination, then modifies one end date at a time in memory. It never writes to the prior panel.

## Optional tokenizer replication

Only if the three matching local tokenizer files and the existing tokenizer environment are already present, the historical standalone counter can reproduce the archived input counts without weights or inference. Use a fresh output filename.

```sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a/measure.py "$dest/panel/prompts.jsonl" "$tmp/measured.json" --runs 8 --4b runs/phase3a/assets/model/tokenizer.json --14b runs/phase3b/large/model/tokenizer.json --gemma runs/phase3e/model/tokenizer.json
cmp "$tmp/measured.json" docs/phase4a2-evidence/receipts.json
```

## Verification record

- Python 3.15.3 passed 266 tests, including 10 new tests. The full Phase 4A.1c stop and the new precedence replay matched the stored evidence. All 19,632 native input measurements used local tokenizer files only.
- An archive of implementation commit `526a69d` under Python 3.12 with `-E -S -B` reproduced creation and verification byte for byte and passed all ten focused tests. Replaying a receipt verifies software and inputs. It does not validate the research assumptions.
- A separate local parser based on the previous coordinator audit matched all 6,544 expected authorities, permissible totals and answers. A local Node smoke test used simulated controls to check the 96 presets, 2,584 individual coordinator presentations and all 14 worksheet exports. These supplementary scripts are in the ignored local working folder. Browser rendering and human clarity remain unverified.
- A before-and-after local comparison covered 1,779 existing run and review artifacts, including 21 ledgers and 637 earlier pinned files. It excluded the new Phase 4A.2 directory, models, environments, caches, browser profiles, symlinks and system metadata. The first occupancy rehearsal remains under `runs/phase4a2/preflight/`. The final review uses the corrected version in `runs/phase4a2/review/`.
