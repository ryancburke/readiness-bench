# Rebuild and review Phase 4A.3 offline

Use the repository root, a fresh directory, Python 3.12 or later and standard-library SQLite. No package installation, model, credential, hosted service or inference command is needed. The stored token counts are checked as data. Earlier studies retain their own commands. The [stopping rule](phase4a3-stop.md) and [design](phase4a3-design.md) describe scope.

## Reproduction

~~~sh
dest=runs/local-review-4a3
python3 -B -m readiness_bench.phase4a3 create "$dest"
python3 -B -m readiness_bench.phase4a3 verify "$dest" | cmp - docs/phase4a3-evidence/decision.json
python3 -B tests/phase4a3_independent.py "$dest"
python3 -B -m readiness_bench.phase4a3.paths | cmp - docs/phase4a3-evidence/path-checks.json
python3 -B -m readiness_bench.phase4a3.sensitivity "$dest" | cmp - docs/phase4a3-evidence/sensitivity.json
python3 -m unittest -v tests.test_phase4a3
python3 -m unittest -v
~~~

Both main commands regenerate the panel, check the matched evidence, primary and diagnostic schedules, native token receipts, mock faults and economics, and verify the coordinator and reader files. Creation refuses an existing target. Verification rejects missing, additional, changed and symlinked study files. The only expected decision is <code>hold_for_independent_review</code>. No samples have been reserved for confirmation.

The independent checker reads the public prompts before opening any keys. It reconstructs the table or graph from the visible headers and predicates, joins on dates, uses fractional arithmetic, enumerates alternatives and compares the authority, all admissible totals or net values, and the required answer. It imports no project code. It was written during the same engineering exercise. Independent human and external implementation review remain outstanding.

For a single generated public prompt saved as plain text, use <code>python3 -B -m readiness_bench.phase4a3 resolve path/to/prompt.txt</code>. The resolver is for this finite grammar only. Never pass it to a model. No output file from a run should be edited to try a counterfactual. Make a separate copy of the text.

| Location inside the new directory | Audience and use |
|---|---|
| <code>prompts.jsonl</code> | Public records contain an opaque ID and a prompt. Only the prompt string could enter a future authorised fresh context. |
| <code>private/key.jsonl</code> | Coordinator-only outcomes, admitted worlds, grouping and pairing. Preserve the separation. |
| <code>private/inspect.html</code> and <code>private/pairs.json</code> | Local coordinator page with 24 examples, marked differences and answers. Keep it away from blind reviewers. |
| <code>blind/</code> | Fourteen standalone worksheets without solutions, scripts or external resources. |
| <code>private/readers.json</code> | Coordinator mapping from form code to abstract item, view, task and answer. |
| <code>design.json</code>, <code>budget.json</code>, <code>rehearsal.json</code> | Structural audit, native length checks and synthetic fault tests. Numerical controls are generated in memory. |
| <code>manifest.json</code> and <code>decision.json</code> | SHA-256 integrity records and stopping decision. The versioned design and assumptions live under <code>readiness_bench/phase4a3/</code>. |

The original development workspace uses <code>runs/phase4a3/review/</code>. A clean copy can produce identical files in any fresh location. The ignored workspace directories and raw ledgers are outside Git. Keep any irreplaceable files in private backups. Do not upload volunteers' responses.

## Reader procedure

A volunteer should receive only one standalone file, independently of other participants. The form code designates a rotation, never a person. There are seven fresh cases for each task, independent of the scored panel. Each form presents one task and rotates all seven representations across its cases. Each of the 98 task/item/view cells occurs once across the 14 forms. Two independent readers per form would require 28 returns, with each person seeing seven items. Smaller coverage is partial clarity feedback. Repeated formats or responses do not create more independent business cases.

Ask for voluntary participation, allow skips and use no real company information. Record only the form code, item number, exact choice or skip, perceived clarity and the minimum necessary feedback. Obtain consent and agree retention. Keep returns separate from this workspace and other reviewers. No contact or collection is automated. The previous phase's JSON return protocol does not apply to these paper worksheets.

Before providing any key, log ambiguity about date conventions, relationship direction, meter readings, uncertainty, costs, positive ties and the distinction between NONE and REVIEW. Investigate every disagreement, shared wrong answer and skip. Record the text, finding, independent recalculation, disposition and any need for a fresh unexposed reader. Agreement alone is insufficient to validate the decisions. Retire changed forms and issue a new version if the evidence or wording changes.

Ask separate domain reviewers whether a report-date policy would apply retrospectively, which revision can legitimately be used, whether recoveries are avoidable, whether the register is complete, who can repair a reading, which losses matter, and whether a graph would be maintained for other decisions. Use general experience and fictional examples. The earlier [domain questions](phase4a2-domain.md) are useful after any blinded work.

## Optional native token replay

Use this only where the historical local tokenizer files and matching environment already exist. The counter checks hashes and library versions against the earlier snapshots and reads tokenizer JSON only. Choose a new destination file. The arrays follow the exact order of the public schedule. Each row gives the full chat input length and the first and last notice or contract token offsets. Their definitions are specific to these templates.

~~~sh
runs/phase3a/assets/venv/bin/python -I -B readiness_bench/phase4a3/measure.py "$dest/prompts.jsonl" "$dest-counts.json" --4b runs/phase3a/assets/model/tokenizer.json --14b runs/phase3b/large/model/tokenizer.json --gemma runs/phase3e/model/tokenizer.json
cmp "$dest-counts.json" docs/phase4a3-evidence/counts.json
~~~

Before a future inference proposal, specify frozen model versions, independent model selection, quantisation, reasoning mode, sampling, template, hardware, context, retry and failure policy, hidden compute accounting, latency and budget. Randomise by independent unit with counterbalanced system order. Preserve paired public inputs, fresh contexts, complete ledgers and exact outcome denominators. A new review and explicit authorisation are required.
