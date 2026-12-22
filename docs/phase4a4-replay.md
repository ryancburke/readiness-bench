# Rebuild and inspect Phase 4A.4 offline

Use the repository root, an unused destination, Python 3.12 or later and standard-library SQLite. No dependencies, network, credentials or model access are needed for replay. These commands create synthetic cases and test simulated faults. There is no inference command.

~~~sh
dest=runs/local-review-4a4
python3 -B -m readiness_bench.phase4a4 create "$dest"
python3 -B -m readiness_bench.phase4a4 verify "$dest" | cmp - docs/phase4a4-evidence/decision.json
python3 -B tests/phase4a4_independent.py "$dest" | cmp - docs/phase4a4-evidence/independent.json
python3 -m unittest -v tests.test_phase4a4
python3 -m unittest -v
~~~

Both main commands regenerate the files and compare them with the [pinned manifest](phase4a4-evidence/manifest.json) and receipts. Creation refuses an existing destination. Verification rejects missing, additional or altered study files and symbolic links in place of study files or directories. Preserve the original output. For new experiments use another location and version. The sole expected decision is `hold_for_review_before_phase4b`.

The [independent check](../tests/phase4a4_independent.py) uses the frozen standalone 4A.3 reader. It parses every public text, computes admissible outcomes and records predictions before opening the private key. It checks every action, monetary or meter total, basis and applicable authority against the key. It ignores optional computed records when deriving the answer. The main public solver checks their consistency independently. To inspect one synthetic prompt from this grammar, save only its text and use `python3 -B -m readiness_bench.phase4a4 resolve example.txt`. Only exact generated text is supported. Keep that solver outside any future model environment. Private monetary totals use 10,000 integer units per pound.

## Which files to open

The development checkout contains a local package at `runs/phase4a4/review/`. The directory is deliberately ignored by Git. A new clone can regenerate identical files. Keep prompts, answers, reports, voluntary feedback and any future responses separate.

| Relative file | Use |
|---|---|
| `private/inspect.html` | Coordinator page with 24 side-by-side comparisons, highlighted changes and hidden references. Open locally. |
| `private/pairs.json` | Ordered ID pairs from the public schedule |
| `blind/*.html` | Eight standalone worksheets with six cases each, without links, scripts, marks or keys |
| `private/readers.json` | Coordinator map of form code and item number to ID and expected action |
| `prompts.jsonl` | Public envelopes with two fields, ID and prompt. Only prompt text could ever be model-visible. |
| `private/key.jsonl` | Private outcomes, possible worlds, grouping, conditions and response order |
| `design.json`, `budget.json`, `rehearsal.json` | Structural checks, token ranges, synthetic faults and provisional economic analysis |
| `manifest.json`, `decision.json` | Reproduction fingerprints and the mandatory review hold |

**Review procedure.** Start with the [coordinator guide](phase4a4-review.md) or inspect the 24 examples before reading that guide if you want to solve them first. The reader forms deliberately sample those same development examples. They replace neither the distinct [4A.3 clarity exercise](phase4a3-replay.md) nor a future unexposed evaluation. The 48 selected texts cover 12 factories and 11 portfolios. Pairs 21 and 22 reuse portfolio 30. Each form contains six different units from just one task. No form contains both sides of any comparison. The assignment is for clarity feedback only, with no estimate of between-person treatment effects.

For later voluntary review give a person only one standalone blind form. Keep this guide, Git repository, answers, annotated examples, hypotheses and other returns separate. Allow skips, no identifying information and withdrawal. Ask for the form code, item, one label or SKIP, any ambiguous rule and a short explanation if desired. Agree consent, storage and deletion first. Keep returns outside Git. Record disagreements, the relevant clause or data, independent recomputation and the resolution. A second reader seeing the answers cannot provide blind replication. One pass over eight forms covers every side once. Two independent passes would need 16 separate returns. No contact or collection is automated.

## Optional native-token recount

The standard replay verifies stored token counts against the public file and the three recorded local tokenizer identities. To recalculate them independently, only if the previous local tokenizer environment and tokenizer JSON files already exist, use the public file and an unused output path. The earlier standalone counter reads tokenizer definitions only. It never loads weights or generates text.

~~~sh
runs/phase3a/assets/venv/bin/python -B readiness_bench/phase4a3/measure.py "$dest/prompts.jsonl" runs/local-4a4-counts.json \
  --4b runs/phase3a/assets/model/tokenizer.json \
  --14b runs/phase3b/large/model/tokenizer.json \
  --gemma runs/phase3e/model/tokenizer.json
cmp runs/local-4a4-counts.json docs/phase4a4-evidence/counts.json
~~~

## Before considering any next phase

Revisit the [stopping rule](phase4a4-stop.md), [statistical and cost plan](phase4a4-analysis.md) and [design evidence](phase4a4-evidence/design.json). Confirm that the proposed risk units and coverage policy make business sense. Any subsequently authorised interface diagnostic would require a separate frozen set of eight tables, labels, snapshots, templates, compute settings, order and failure policy. None are generated or scheduled by this release.
