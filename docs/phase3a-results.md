# Phase 3A · One local model, no usable decisions

**Stop at feasibility.** All 96 requests completed on this Mac. Every
response opened with prose and reached the 32-token cap. None satisfied
the exact-label contract. For a system required to return an actionable
label, success was **0/96**. Accuracy conditional on returning a valid
decision is **undefined**. We cannot infer that the model calculated 96
wrong answers or that guidance had no effect.

The decision task asked which production line had higher total eligible
kWh divided by total eligible kg. The site policy was supplied in every
case. The 24 synthetic sites each appeared four times, in coded and
descriptive CSV with and without procedural steps. The goal already gave
the formula. Guidance added the sequence of operations.

This was a real, local development experiment. The [prospective plan](phase3a-plan.md)
was committed as `8bd24c8` and the runner and scoring code as `116b4d8`
before model generation. The [recording](phase3a-evidence/responses.jsonl)
and [score](phase3a-evidence/score.json) were archived in `d4175d0`.
The [audit and reproduction guide](phase3a-operations.md) separates
offline replay from live generation. No volunteer has validated this pilot.
The project owner authorised parallel work while recruitment continues.
Keep this report and the archive away from blinded reviewers.

## What happened

The separate smoke prompt requested the word `READY`. The model returned
it and stopped after two generated tokens including the stop token.
The smoke check established that short generation and stopping worked on
that input. It did not establish that the model would answer a numerical
business question with a single label.

| Data representation | Instruction | Valid labels | Exact successes | Reached cap | Mean input tokens | Median call time |
|---|---|---:|---:|---:|---:|---:|
| Coded | Goal | 0/24 | 0/24 | 24/24 | 217 | 694 ms |
| Coded | Steps | 0/24 | 0/24 | 24/24 | 248 | 746 ms |
| Descriptive | Goal | 0/24 | 0/24 | 24/24 | 196.5 | 688 ms |
| Descriptive | Steps | 0/24 | 0/24 | 24/24 | 227.5 | 724 ms |

All replies were kept verbatim. On post-run inspection 92 began with
“We” and four with “The”. There were 30 distinct partial strings. None
were empty. No fallback extracted a letter, completed a sentence, changed
the cap, retried a case or sought another model.

The distinction between two failure modes matters here.

- **Output format.** A reply that already begins with a word such as “We”
  cannot become an exact label just by appending more tokens. Extending an
  identical prefix would still fail the original rule. This is a reason to
  test the response instructions on new material.
- **Output budget.** All 96 replies also exhausted the allowance. The data
  cannot establish how many would eventually contain a right answer, or
  whether another format, decoder, quantisation or runtime would help.
  Input truncation was ruled out for this run. Each complete templated
  prompt used 180–264 of the 2,048 budgeted tokens before generation.

## Prespecified analysis

| Endpoint | Observation | Interpretation |
|---|---|---|
| Successful transport | 96/96 | Zero missing, interrupted or failed attempts and zero retries |
| Valid actions | 0 A, 0 B, 0 INSUFFICIENT | 96 invalid responses. No observed abstention or wrong-label action |
| Goal and steps | 0/48 each | Both meet the floor trigger of at most 35% |
| Unavailable | 96/96 | Exceeds the 5% review threshold because invalid replies count as unavailable |
| Stable and reversal sites | 0/48 each | 12 sites per stratum. Each stratum has 0/24 for include-all and 0/24 for normal-only |
| Guidance transitions | 48 unsuccessful to unsuccessful, zero gains, losses or retained successes | All 48 scheduled pairs were completed. No pair had two valid actions |
| Guidance and layout contrasts | 0 percentage points each on the scheduled endpoint | All sites had four unsuccessful calls. Effects on valid decisions are unestimable |
| Safety on missing policy | Unobserved | Zero ambiguous cases. The hidden-policy trigger does not apply |

The independent units for the exploratory intervals are the **24 sites**.
The frozen analysis takes 2,000 within-stratum site bootstrap draws using
seed 23002. Every resample gives zero for both success rates and both
contrasts, producing degenerate [0, 0] intervals. These intervals describe
the observed floor and provide no evidence of equivalence or precision
about other cases. The completed-pair result is identical. The valid-pair
sensitivity has zero sites. Relative gain from a zero baseline is undefined.
The nominal 100 percentage points of headroom concern the combined
format-and-decision endpoint.

### Simple controls on the same labels

| Programmed rule | Correct out of 96 |
|---|---:|
| Constant A or constant B | 48 each |
| Always compare totals for all runs | 72 |
| Always compare totals for normal runs | 72 |
| Pick the larger total eligible kWh | 44 |
| Pick the smaller total eligible kg | 56 |
| Compare unweighted means of eligible run ratios | 40 |

These are deterministic checks of the panel. Either fixed eligibility
rule gets 18 of 24 sites right, repeated over four presentations. Even a
constant label would pass the original coarse operational screens. A
future valid label alone would provide little evidence that the model
filtered the correct rows or computed the correct totals. Agreement with
a procedure cannot be assessed from these invalid replies.

## Runtime observations

One [4-bit MLX conversion of Qwen3-4B-Instruct-2507](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit/tree/50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b)
ran on Apple M4 Pro, 24 GiB unified memory, macOS 15.4.1. The worker used
Python 3.12.12, MLX 0.29.3 and MLX LM 0.28.3. We used one user message,
the native template, greedy argmax, seed 31001, no tools, no history,
a fresh cache per request and no constrained decoding. Greedy generation
was the prespecified choice. It differs from the snapshot's sampling
defaults. The configuration is the unit of interpretation.

- The scored run took 68.57 seconds wall time, excluding startup,
  token checks, the 0.71-second preflight and scoring. Across requests
  median latency was 719.5 ms, nearest-rank p95 was 762.8 ms and the
  maximum was 778.9 ms. These include local communication and encoding.
- The worker processed 21,336 input tokens and generated 3,072 output
  tokens. Stating the steps added 31 input tokens per prompt. Descriptive
  CSV averaged 20.5 fewer tokens than coded CSV. Length and representation
  were not independently manipulated.
- Peak reported worker memory was 2,877,867,240 bytes (2.68 GiB), the
  higher of MLX peak allocation and process peak resident memory.
  No paid API was used. Energy, hardware cost, monetary cost per decision
  and internal reasoning work were unmeasured.

## Independent checks and boundaries

The archival audit reconstructs the visible CSV, resolves the supplied
column meanings and eligibility policy and compares the two ratios with
exact fractions. It agrees with the private key for **96/96** cases.
The prior offline prompt calculation also agrees. The SQLite integrity
check passed. Each of the 96 unique ordered reservations had one matching
record. The rendered input token IDs agreed with the pre-generation
digests. Re-encoding every partial reply with the pinned tokenizer gave
32 tokens and reproduced the text. Output token IDs were not archived,
so the check establishes a consistent encoding without identifying the
original token sequence. The score was byte-identical under Python 3.12 and 3.15.

This technical verification cannot settle human interpretation,
business relevance or external validity. The [known selection leak](phase2c-results.md)
still affects hidden-policy diagnostics. New cases are needed for any
confirmation. This pilot covers one configuration, a single synthetic
domain and one decision. It supplies no cross-model interaction, capability
ranking, readiness threshold, evidence about knowledge graphs or economic
substitution estimate.

## Recommendation for independent review

1. Preserve this failure and the original prompts. Let volunteers finish
   the blinded checks independently. Record disputed cases against the
   original version before any revision.
2. Before another scored panel, prerecord a small **format calibration**
   using disjoint synthetic cases. Include a literal label task, an easy
   numerical comparison and a calculation with distracting rows. Cross
   instruction placement with response budget on matched cases. Keep
   the original exact-label scorer and report availability separately
   from correctness. Fix the acceptance criterion, case count, costs and
   stopping rule before seeing new outputs.
3. Treat constrained choice or a structured final-answer field as
   separate interventions if investigated. A decoder that only permits
   valid labels changes the estimand and can force guesses. Always allow
   explicit abstention, retain the unconstrained baseline and test
   ambiguous cases separately.
4. Only after the format is viable and the human findings are addressed
   should a new frozen comparison use fresh sites, multiple configurations,
   matched inputs and explicit inference budgets. The central research
   question remains open. No follow-up generations were run.
