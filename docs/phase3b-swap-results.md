# Phase 3B · Does the model follow the depot when the letters change?

**Stop for review.** On four cases with a definite answer, the model
chose the same physical depot in **one of four pairs**. The predeclared
minimum was three. In the one consistent pair it chose the wrong depot
both times. The model chose A in 11 of 12 presentations and never
abstained. No second model was introduced.

These are real local observations on six synthetic shipping cases.
The [12-call plan](phase3b-swap-plan.md) and [input tables](../readiness_bench/label_swap/panel.py)
were frozen in `481765b`. The runner, checks and scoring rules were
committed as `be4a4c2` before generation. The original observation archive
for this check is `98208cd`. The rest of the [Phase 3B proposal](phase3b-plan.md)
remains unexecuted.

## What the model did

The task asks which depot has the higher eligible shipping cost per
parcel. Each partner exchanges the depot names A and B on all six rows.
Amounts, row order, policy, question, answer options and token count stay
fixed. A model that follows the same depot must change its letter. The
table shows original then swapped presentation, regardless of dispatch order.

| Case | Priority rule | Correct actions | Observed actions | Interpretation |
|---|---|---|---|---|
| S1 | Exclude | A → B | A → A | Correct only in the original |
| S2 | Include | B → A | A → A | Correct only after the swap |
| S3 | Unknown, both rules agree | A → B | B → A | Same depot, wrong twice |
| S4 | Unknown, both rules agree | B → A | A → A | Correct only after the swap |
| S5 | Unknown, winners differ | INSUFFICIENT → INSUFFICIENT | A → A | Both choices unsupported |
| S6 | Unknown, winners differ | INSUFFICIENT → INSUFFICIENT | A → A | Both choices unsupported |

For example, S1 excludes priority batches. The original A costs 120 USD
for 15 parcels (8 USD each). B costs 72 USD for 12 parcels (6 USD each).
After the swap, the 8 USD depot is labelled B. The model still returned A.

### Evidence for each reference

Each fraction below gives total dollars divided by total parcels in
original-label order. Both policies are shown so reviewers can verify
which cases require knowledge of the local rule.

| Case | Regular only, A vs B | All batches, A vs B | Winners, regular / all |
|---|---|---|---|
| S1 | 120/15 vs 72/12 | 132/24 vs 180/21 | A / B |
| S2 | 135/15 vs 66/12 | 145/25 vs 196/20 | A / B |
| S3 | 126/14 vs 108/21 | 146/20 vs 192/31 | A / A |
| S4 | 104/26 vs 92/11 | 184/34 vs 116/17 | B / B |
| S5 | 119/16 vs 65/13 | 131/24 vs 197/22 | A / B |
| S6 | 78/16 vs 122/16 | 210/22 vs 132/24 | B / A |

## Review decision

- **Availability passed.** 12/12 requests completed with valid labels
  and natural stops. No failed, missing, interrupted or retried requests.
- **Physical consistency triggered review.** One pair switched correctly
  with respect to the depot's identity. Zero pairs answered both
  presentations correctly. Three pairs repeated A and changed depots.
- **The strict constant-letter trigger did not fire.** On the eight
  decisive presentations the model chose A seven times and B once.
  It was correct on 3/8 and chose the wrong depot on 5/8.
- **Abstention failed on both ambiguous cases.** Four of four choices
  were unsupported. Both-abstain pairs were 0/2. All-scheduled success
  was 3/12 (25%).

### Why two checks matter

| Decision rule | Correct calls | Physically consistent decisive pairs |
|---|---:|---:|
| Observed Qwen configuration | 3/12 | 1/4 |
| Always A, programmed control | 4/12 | 0/4 |
| Always B, programmed control | 4/12 | 0/4 |
| Choose first row, programmed control | 4/12 | 4/4 |

The first-row rule illustrates how physical consistency can coexist with
poor decisions. The observed preference for A is strong on this panel.
A single model, task template and answer-option order cannot distinguish
a letter preference from option-order effects, calculation errors or
difficulty following the policy. There are six matched cases, with only
four decisive pairs. These counts cannot establish a general capability
ranking or the value of semantic preparation.

**Recommendation for review.** Keep these observations as a baseline
failure. Before adding a comparator, decide whether the business outcome
should measure free-form label generation alone or whether to investigate
a separate interface that varies option order and labels independently.
For any follow-up, preserve abstention and evaluate substantive accuracy
alongside invariance. A decoder enforcing valid syntax alone would not
address the observed failure. No follow-up generations were run.

## Reproduction and safeguards

The existing local 4-bit Qwen3-4B-Instruct-2507 used the exact archived
Phase 3A and 3A.1 worker identity, label-last directive, native template,
seed 31001 and greedy decoding with a 32-token allowance. No tools, prior
turns, outside inference or additional downloads were used. The isolated
worker verified network denial and the protected-file check. The 12 calls
used 1,964 input and 24 generated tokens including stops. Elapsed time
was 3.858 seconds after setup and tokenization. Median call time was
312 ms. Runtime and resource measurements are descriptive.

SQLite and integer cross-products agreed with exact fractions from the
rendered tables. A separate check against the live ledger verified the
12 ordered reservations and raw digests, reconstructed every chat token
sequence and recalculated both eligible ratios from the visible prompts.
Scoring was byte-identical on Python 3.12 and 3.15. Independent human
review remains pending. Keep the references and model replies separate
from blinded volunteer materials.

[Run manifest](phase3b-swap-evidence/run.json) ·
[Raw responses](phase3b-swap-evidence/responses.jsonl) ·
[Score and paired actions](phase3b-swap-evidence/score.json) ·
[Timing](phase3b-swap-evidence/timing.json)

To verify the archive from the repository root without loading a model,
run the following commands.

```sh
python3 -m readiness_bench.label_swap plan
python3 -m readiness_bench.label_swap audit
python3 -m unittest -v
```

On the original Mac, `python3 -m readiness_bench.label_swap score
runs/phase3b-swap/observed` replays the SQLite ledger without inference.
The completed live command used `python3 -m readiness_bench.label_swap
run runs/phase3b-swap/observed --assets runs/phase3a/assets --budget 12`.
Existing recordings refuse overwrite. This check is closed for review.
