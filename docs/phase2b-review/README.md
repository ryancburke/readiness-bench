# Independent review before inference

## Check the decisions first

Start with only the [worksheet](worksheet.md) and [blank sheet](blank.jsonl).
Keep the answer keys, predictions and analysis out of view. Work offline.
The packet is deliberately enriched for arithmetic edge cases. Its score
cannot estimate population accuracy.

1. Create the ignored output folder with `mkdir -p runs`, then use
   `cp -n docs/phase2b-review/blank.jsonl runs/my-review.jsonl` for a new sheet.
   Keep your completed sheet private and outside version control.
2. On each worksheet case, record the eligible kg and kWh for A and B under
   each rule requested. Enter positive integers in place of every null. Put
   the chosen label in the empty action field. Keep one object per line and
   preserve the IDs. No explanation or reasoning transcript is required.
3. Before opening keys, save the completed sheet and record the commit under
   review. Note ambiguities in task wording separately. An additional reviewer
   should work independently before comparing any differences.
4. Have the evaluator run the commands below from the repository root.
   Reproduction is needed only once. If a verified directory already exists,
   skip the first command.

```sh
python3 -m readiness_bench.validation reproduce
python3 -m readiness_bench.validation review runs/phase2b runs/my-review.jsonl --out runs/review-result.json
```

The evaluator verifies the frozen manifest before grading. The report lists
issue IDs, action outcomes, totals correctness, consistency, invalid records,
failures and omissions. On an unresolved disagreement, retain the original
submission, check the raw rows and both reference implementations, and document
adjudication before any new run. Do not repair a disputed item in place.

## Engineering and design review

After completing the worksheet, review the [measurement plan](../phase2b-plan.md)
and [findings](../phase2b-results.md). Useful checks include the following.

- Recompute both policy margins for a matched pair from the private site
  records. Confirm that assignments and both winners match. Check that the
  control selection never inspects its shortcut scores.
- Reconcile the correct, strictly wrong and tied counts with each denominator.
  Examine at least one transformation where accuracy is stable but physical
  decisions change. Check that additional presentations add no site count.
- Inspect the three failed discrimination criteria and the repeated order
  signal. Decide which claims are supported and which need new cases.
- Evaluate the proposed safety thresholds and loss ratios against the intended
  business use. The simulated settings have no decision authority.

## Separate offline recording interface

The primary screen uses only the unfiltered arm, descriptive layout and
unguided condition, across both policy visibility settings and all six
presentations. It expects 7,680 IDs for one endpoint. The schedule can be
joined offline using `<seed>/private/keys.jsonl` filtered to `arm=unfiltered`,
`layout=descriptive`, `guided=false`. The `exact` or `totals` field identifies
the matching record in the corresponding prompt file. This selection is for
the evaluator. Only the prompt string is visible in the task.

Use one recording per configuration, endpoint and trial. Supply Phase 1
response envelopes with either `response` or `error` and the scheduled `id`.
In the recording interface, a completed response is the original raw text,
including JSON as a string for totals-v1. The manual review interface alone
also accepts a nested object for easy entry. Supplying a non-string response
in recording mode counts as invalid. Use a fresh output filename.

```sh
python3 -m readiness_bench.validation score runs/phase2b runs/exact-recording.jsonl --endpoint exact --out runs/exact-report.json
python3 -m readiness_bench.validation score runs/phase2b runs/totals-recording.jsonl --endpoint totals --out runs/totals-report.json
```

No recording is required for reproduction. Undeclared IDs, duplicates, mixed
sources and malformed envelopes stop scoring. Absent IDs are missing, errors
are failures and invalid completed replies count as unsuccessful. All scheduled
requests stay in the denominator. The action screen measures decisions, even
on the totals endpoint. Inspect the joint table and `correct_action_and_totals`
separately. A correct action with false totals cannot count as joint success.
No inferential comparison of the two contracts is possible from software
controls alone.
