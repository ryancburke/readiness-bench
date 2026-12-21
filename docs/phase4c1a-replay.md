# Phase 4C.1a · Offline review and reproducibility

Read the [findings](phase4c1a-review.md) and [analysis contract](phase4c1a-analysis.md) before interpreting the package. Everything below is local. No model, network, credentials, human submissions or paid service are required. The [decision](phase4c1a-evidence/decision.json) intentionally reports a hold.

## Replay the archive

From the repository root use Python 3.12 or newer with standard-library SQLite, and a shell supporting pipefail. All comparisons are silent on success. A fresh directory is required. The CLI will not overwrite a package, accept extra files, or silently change an archived receipt.

~~~sh
set -eo pipefail
review=$(mktemp -d)
evidence=docs/phase4c1a-evidence
base=docs/phase4c1-evidence
python3 -B -m readiness_bench.phase4c1 create "$review/original" | cmp - "$base/decision.json"
python3 -B -m tests.phase4c1_independent "$review/original" | cmp - "$base/independent.json"
python3 -B -m tests.phase4c1_review_audit "$review/original" | cmp - docs/phase4c1-review.json
python3 -B -m readiness_bench.phase4c1a create "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m readiness_bench.phase4c1a verify "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m tests.phase4c1a_independent "$review/panel" | cmp - "$evidence/independent.json"
python3 -B -m tests.phase4c1a_challenges "$review/panel" | cmp - "$evidence/challenges.json"
python3 -B -m unittest -v tests.test_phase4c1a
~~~

Run `python3 -m unittest -v` for the whole project. The installed coordinator copy is at `runs/phase4c1a/review`. Use the freshly generated `$review/panel` on another machine. The original CLI is unchanged. The new one rebuilds and checks the original files in memory, even without the earlier runs directory.

The [independent reader](../tests/phase4c1a_independent.py) computes from public text before reading keys and checks the individual quantities of prepared tables, including the losing site's value. It reuses the established independent records parser and separate case comparator. It does not import the ticket construction code. The [challenge script](../tests/phase4c1a_challenges.py) is a different check, using the deliberately incomplete reader from the earlier review. Run both. The CLI verifies binding to their archived evidence. It does not replace these separate calculations.

## Review locally

Open `private/inspect.html` inside the panel. It is self-contained and includes answer keys even when the panels are collapsed. Keep it with the coordinator. Select a decision, unit, comparison and wording. Toggle L2 and L4 on the same pair. Amber marks different lines, so pure row reordering needs a visual comparison of position. Expand the reference only after deciding what should change. Use the original inspector for the full initial panel.

| Path inside the package | Use |
|---|---|
| `public/prompts.jsonl` | Only an opaque ID and one prompt per line. Only the prompt string could ever be model-visible |
| `private/key.jsonl` | Expected actions, components, ambiguous worlds, metadata and original anchor references for order controls |
| `private/readers.json` | Evaluator map and answers to the blinded items |
| `blind/form-N.md` and `blind/form-N.jsonl` | One worksheet and empty reply template for each form number |
| `design.json`, `budget.json`, `rehearsal.json` | Construction counts, token evidence and synthetic scorer checks |
| `manifest.json`, `decision.json` | Source, evidence, output bindings and the stop |

Keep notes and any future returns outside both archives. Never share the inspector, private references, whole run folder or paired audit with blinded readers. Do not mix the original and supplemental worksheets under a single form number.

## Independent human review is still pending

No volunteers have been contacted. Under separate approval use independent, numerate volunteers outside the workplace and the earlier [4C.1 worksheets](phase4c1-replay.md). Preserve disagreements and missing submissions. Record no names, employment details or real company data in the research files.

* The new four forms rotate the same 16 separate development units. No unit overlaps the 24 study units or the original 12 reader units. Each reader sees one version of each item. There are eight direct, four authority, two amounts and two prepared-value questions per form.
* Assign the next form in enrolment order, 1 through 4. For semantic review aim for two independent readings per version. Fewer returns leave partial coverage. Allow a calculator, a break and anonymous notes. Never replace a dissenting reader to improve agreement. A participant who has seen the keys cannot supply a blinded reading.
* Direct items rotate view and question. For components vary record orientation and view. For verified figures vary candidate and option order with one wording per task. The original worksheet set still covers both phrasings and both types of unresolved policy. These tasks examine comprehension. They cannot estimate a population error rate.
* **Coordinator limitation.** By chance all four new direct energy items and the energy verified example require B. The energy forms cannot establish absence of a letter preference. All form versions retain the same keys. Keep the draw, assess the reasoning and report the limitation. Do not send this paragraph or this guide to readers.
* Separately code objective, direction, applicable authority, units, meaning of each output field, reason for REVIEW or NONE, and the difference between uncertainty that matters and uncertainty that cannot affect the winner. Distinguish a calculation error from a change of interpretation, a misplaced column or a disputed rule. Inspect errors in both directions. Have unresolved cases independently adjudicated.
* Any unresolved material disagreement about the prompt, allowed answers, governing source, reference or leakage holds the study. A human pass alone cannot clear the installation flag, approve a runtime or start inference.

## Optional tokenizer recount on the original Mac

After the first command block, the previously installed tokenizer libraries and local tokenizer JSONs can check every saved stream. The counter uses no model runtime or weight file. Do not install or download anything for this check.

~~~sh
set -eo pipefail
text="$review/panel/public/prompts.jsonl"
old=runs/phase3a/assets/venv/bin/python
new=runs/phase4c0/assets/venv/bin/python
counter=readiness_bench/phase4c1/measure.py
"$old" -I -B "$counter" "$text" 4b runs/phase3a/assets/model/tokenizer.json | cmp - "$evidence/tokens-4b.json"
"$old" -I -B "$counter" "$text" 14b runs/phase3b/large/model/tokenizer.json | cmp - "$evidence/tokens-14b.json"
"$old" -I -B "$counter" "$text" gemma runs/phase3e/model/tokenizer.json | cmp - "$evidence/tokens-gemma.json"
"$new" -I -B "$counter" "$text" 9b runs/phase4c0/assets/model/tokenizer.json | cmp - "$evidence/tokens-9b.json"
~~~

Before this phase the preservation inventory in `runs/phase4c1a/history.json` covered 5,575 historical files including 28 ledgers. Its SHA-256 is `963d8111f98514e1efd697de083505d6b91dc0c9fac89aeac42929a7262b99d0`. It includes the earlier 5,534-file snapshot and its covered files. It excludes model assets, environments, temporary caches, symlinks, system metadata and the new phase directory. On this Mac `python3 -B runs/phase4c1a/history.py` compares the current inventory with the saved one.
