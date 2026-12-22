# Phase 4C.1 · Independent review and offline replay

Use the repository root with Python 3.12 or newer and SQLite. The main replay needs only the standard library. The [study design](phase4c1-design.md), [analysis](phase4c1-analysis.md) and [sampling amendment](phase4c1-amendment.md) explain what is being reviewed. No credentials, weights, internet or generation command are involved.

## Coordinator review

The local copy is under `runs/phase4c1/review`. Open **`private/inspect.html`** locally for the 24 units, 168 states, both wordings, paired metadata and diagnostic questions. Choose a business decision, unit, condition and wording. Amber highlights the changed metadata. Answer keys and diagnostic answers are behind expandable panels. This page embeds answers even when the panels are closed. Keep it private. There is no tracking or remote code.

| File inside a rebuilt package | Audience and contents |
|---|---|
| `public/prompts.jsonl` | Synthetic messages and opaque IDs only. Only a single prompt string could ever be model-visible |
| `private/key.jsonl` | Evaluator references with task, conditions, unit, admissible cases and action or component targets |
| `blind/form-N.md` and `blind/form-N.jsonl` | One worksheet and empty reply template for one independent reader |
| `private/readers.json` | Coordinator map of opaque reader items to their conditions and keys |
| `design.json`, `budget.json`, `rehearsal.json` | Mechanical balance, tokenizer measurements and simulated scoring checks |
| `manifest.json`, `decision.json` | Reproducibility bindings and the zero-budget hold |

Two examples for the coordinator, with no model responses.

* **Energy factory 15, conflict.** The two possible policies imply different choices. With all runs, 289/573 is below 430/845. With production alone, 114/330 is above 168/603. The correct decision is INSUFFICIENT. Check that the word “greater” retains the original direction and that neither view resolves the conflict upstream.
* **Portfolio 1, covered.** Both facilities qualify. B has £1,757 against A's £1,756. Inspect expired and uncertain coverage on the same unit before judging the calculation. One pound tests the discrete choice rule. It cannot justify a real-world fee for human review.

## Human review proposal

**No reader responses have been collected and no one has been contacted.** This is a proposed semantic review process for approval. The independent program checks arithmetic and keys. People should assess what a reasonable decision maker understands.

The reader sample is separate from the draw. Six unused development factories and six unused portfolios supply the examples. They remain exposed development material. The packet covers effective authority, ambiguous and invariant missing information, coverage loss, a tie with positive value, an unprofitable choice and a stable decision under uncertain coverage. Each item appears across all four combinations of view and wording, once per form. No one sees a repeated unit in a form. Each reader gets three of each combination. The first-line question and data differ naturally between tasks. Keep the condition codes and answer key out of the worksheet.

1. Recruit independent, non-work volunteers with enough numeracy to interpret records. Record only anonymous reader codes and broad relevant experience, with permission. Avoid recruiting anyone who has seen the keys or model outcomes. Rotate readers through form numbers 1–4 in enrolment order. Aim for two independent readings per version, eight readers total. With fewer, mark coverage partial. Do not recruit selectively to replace a disagreement.
2. Share only one matching worksheet and blank template per reader after separate permission. Volunteers may use a calculator. Ask for the label, objective, units, governing source, deferral rule and any ambiguity. They may use a text editor or record coded answers on paper. Keep original returns separate from the frozen package. Do not include names or workplace examples.
3. Before consulting model outcomes, compare readers' descriptions of the intended decision against the task definition. For energy distinguish greater consumption per unit from preference, and a ratio of sums from a mean of ratios. For allocation distinguish site eligibility, positive benefit, NONE, uncertainty that changes the decision and a positive tie. Log each disagreement, missing item and suspected typo with the form and code. Check computation errors separately from divergent readings.
4. Use the private map to compare each version's direction, eligibility, authority, units, procedure and answer with its counterparts. Report counts for every cell and missing returns. Seek independent adjudication of disputes. Any unresolved change in meaning, reference error, answer leak or differential procedural help holds the design. Preserve disagreements. If an amendment is necessary, reissue the affected design under a new version and repeat the semantic checks. Never use model accuracy to choose the preferred phrasing. Reader review alone cannot approve inference.

## Reproduce the package

~~~sh
review=$(mktemp -d)
evidence=docs/phase4c1-evidence
python3 -B -m readiness_bench.phase4c1 create "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m readiness_bench.phase4c1 verify "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m tests.phase4c1_independent "$review/panel" | cmp - "$evidence/independent.json"
python3 -B -m tests.phase4c1_stress "$review/panel" | cmp - "$evidence/stress.json"
python3 -B -m unittest -v tests.test_phase4c1
~~~

A successful `cmp` is silent. The full command is `python3 -m unittest -v`. Keep annotations outside the package. Creation requires a new destination. Verification rejects changed content, unexpected files and substituted symlinks. The [independent reader](../tests/phase4c1_independent.py) computes from public text before reading keys and checks the precision and eligibility of verified inputs. The [shortcut check](../tests/phase4c1_stress.py) computes reference-only controls. The [commitments](phase4c1-evidence/manifest.json) include code, prior manifests, the draw and measured token streams.

### Optional tokenizer recount on the original Mac

After the previous block, these commands use only the already installed tokenizer packages and four local tokenizer JSON files. They check the archived runtime versions and file hashes. No MLX model is instantiated. The arguments to the utility are the public schedule, model code and tokenizer path.

~~~sh
text="$review/panel/public/prompts.jsonl"
old=runs/phase3a/assets/venv/bin/python
new=runs/phase4c0/assets/venv/bin/python
counter=readiness_bench/phase4c1/measure.py
"$old" -I -B "$counter" "$text" 4b runs/phase3a/assets/model/tokenizer.json | cmp - "$evidence/tokens-4b.json"
"$old" -I -B "$counter" "$text" 14b runs/phase3b/large/model/tokenizer.json | cmp - "$evidence/tokens-14b.json"
"$old" -I -B "$counter" "$text" gemma runs/phase3e/model/tokenizer.json | cmp - "$evidence/tokens-gemma.json"
"$new" -I -B "$counter" "$text" 9b runs/phase4c0/assets/model/tokenizer.json | cmp - "$evidence/tokens-9b.json"
~~~

The historical preservation snapshot was made before this phase in `runs/phase4c1/history.json` with SHA-256 `5412c24f458d44d51c7d66591f3d8dbe37244b9aa409f1b32b4684a2a098c11d`. It covers 5,534 earlier local files including 28 ledgers. Model assets, environments, temporary caches, symlinks, system metadata and the new phase directory are excluded. The earlier snapshot's 5,516 files were checked separately. No historical benchmark, result, worker environment or protocol was edited.
