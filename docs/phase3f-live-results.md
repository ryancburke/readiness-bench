# Phase 3F · Does a larger model need less preparation?

**These three configurations do not support a general rule that a larger
model can replace data preparation.** Gemma 12B got 50/96 decisions right
from eligible totals, 65/96 when given both candidate rates and the policy,
and **90/96** when shown just the official rates. Which calculation and
policy selection the data system performed made a large difference.
Qwen 14B showed a striking failure on the official-rate comparison. The
direction of the effect depends on the configuration and task.

The practical implication is to test the model together with the service
that supplies its numbers. If an authoritative system already knows the
applicable rule, selecting and computing its metric before presenting it
to the model is worth evaluating. The study cannot price that service or
justify a particular investment in enterprise semantics or graphs.

[Plan](phase3f-plan.md) · [Recorded comparison](phase3f-evidence/comparison.json)
· [Additional comparisons](phase3f-evidence/substitution.json)
· [Offline reproduction](phase3f-live-replay.md)
· [Earlier retrospective analysis](phase3f-results.md)

![Correct responses by task and joint successes on factories where the right line changes with the policy.](phase3f-live.svg)

## What was measured

All 2,592 scheduled requests ran on the local Apple M4 Pro, with no external
inference. The three existing 4-bit MLX configurations received the same
864 prompts in the same shuffled order. The 48 synthetic factories are the
ones studied in Phases 3D and 3E. Each model saw 576 base prompts and
288 counterbalanced presentations on eight of those sites. Each request
started fresh. The additional presentations are excluded from main accuracy.

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

ALL counts every run. NORMAL excludes changeovers. The location of the
higher rate is the answer. Where the policy is unknown, the answer is
INSUFFICIENT only when the two policies produce different winners.
This happens at 24 factories. The other 24 have a stable winner.

Four tasks ask for the winning line. A separate lookup task asks which
lettered column corresponds to the supplied rule. The lookup uses
a different table orientation and response meaning. It measures the
ability to match a supplied policy name to a field. It does not show
that a model knows which policy the organization uses. Each supplied
task has 96 decisions, two per factory. A fixed letter gets 48 right.

| What the model receives or must identify | Qwen 4B | Qwen 14B | Gemma 12B |
|---|---:|---:|---:|
| Look up the applicable column | 79 | 94 | 96 |
| Eligible kWh and kg totals to divide | 53 | 53 | 50 |
| Precomputed official rates only | 49 | 22 | 90 |
| Both rate columns and a description | 45 | 49 | 65 |
| Both rate columns and explicit steps | 44 | 44 | 56 |

The two-column conditions differed only in one sentence pair. The
description and procedure have equal token counts in every matched
prompt under each tokenizer. Other contrasts change the visible fields,
context length or both. The totals already include only eligible runs.
This study does not test the entire raw-data pipeline.

## How much did each intervention help?

Values are within-factory changes in percentage points with descriptive
95% intervals. Each paired estimate weights both supplied policies
equally. Brackets describe variation across resampled factories.

| Change | Qwen 4B | Qwen 14B | Gemma 12B |
|---|---:|---:|---:|
| Official rates minus eligible totals | −4.2 [−19.8, +11.5] | −32.3 [−42.7, −21.9] | +41.7 [+31.3, +52.1] |
| Official rates minus both columns | +4.2 [−7.3, +15.6] | −28.1 [−39.6, −17.7] | +26.0 [+18.8, +33.3] |
| Steps minus description | −1.0 [−8.3, +7.3] | −5.2 [−11.5, +1.0] | −9.4 [−17.7, −2.1] |

**Gemma benefited from the supplied calculation.** Of the 96 paired
decisions, 40 changed from unsuccessful to correct and none went the
other way. Supplying only the official rates instead of both columns
corrected 26 and lost one. Gemma correctly handled the column lookup
and the single-rate comparison separately on 90 matched decisions. On
those same decisions, it chose correctly on 64/90 when asked to use
both columns together, and on 56/90 with steps. These conditional
figures describe observed outputs in different contexts. They cannot
identify a particular internal reasoning process.

**Qwen 14B selected the lower number on 46 of 48 NORMAL cases** in the
single-rate condition. It returned A and B exactly 24 times each. With
ALL it selected the lower value on 28/48. On the fixed eight NORMAL
cases it selected the lower rate 8/8 times in the base version, 8/8
after exchanging labels, 8/8 after exchanging answer order and 7/8
after reversing the evidence. The supplied rates, winners and recorded
actions were independently checked against the original dated meter
readings. We retained the original scoring. The word NORMAL and the
numeric inputs change together, so the cause remains unresolved.
This failure makes a negative preparation gain particularly misleading
as evidence that a larger model needs less help.

**Procedural guidance did not raise average supplied-rule accuracy.**
The steps gained and lost 11 and 12 decisions for 4B, 7 and 12 for
14B, and 3 and 12 for Gemma. In the direction of the original
[protocol](../PROTOCOL.md), the 4B guidance gain minus the 14B gain
was +4.2 points [−6.3, +15.6]. The corresponding 4B minus Gemma
contrast was +8.3 [−3.1, +20.8]. Both intervals include zero, and
both differences changed sign across the subset presentations.
The original lightweight-versus-frontier comparison remains open.

## Can they follow the business rule?

At a reversal factory the model must switch lines when the policy changes.
Always choosing the same letter gets one supplied decision right and
cannot pass both. Success on all three additionally requires abstaining
with UNKNOWN. These are counts out of 24 factories.

| Configuration | Both right with official rates | Both right with both columns | Both right with steps | All three right with both columns | All three right with steps |
|---|---:|---:|---:|---:|---:|
| Qwen 4B | 1 | 0 | 2 | 0 | 0 |
| Qwen 14B | 0 | 8 | 6 | 2 | 3 |
| Gemma 12B | 21 | 2 | 2 | 0 | 2 |

Gemma's 65 correct decisions with both columns split into 39/48 on
stable factories and 26/48 on reversals. It repeated the same line
under both rules at 22/24 reversal factories. When supplied the official
rates only, the data system had already done the policy selection.
The 21/24 joint successes then measure correct comparison of two
separately filtered tables.

### One illustrative factory

Factory 4 is a reversal. The displayed rate columns in kWh/kg were

| Line | ALL | NORMAL |
|---|---:|---:|
| B | 0.942 | 1.244 |
| A | 1.053 | 0.784 |

Gemma correctly identified the column for each rule in the lookup
task. It also chose A under ALL and B under NORMAL with the official
rates alone. With both columns visible it answered B under ALL, B
under NORMAL and B under UNKNOWN. Adding the procedure changed only
the last response to INSUFFICIENT. The corresponding records in the
[Gemma archive](phase3f-evidence/gemma/responses.jsonl) are rows 790,
211 and 479 for the descriptive version and 497, 521 and 361 for the
guided version, in that rule order. This example was selected after
reviewing results.

## Missing policy changes the effect of guidance

Each entry compares the description with the steps, in that order.
There are 24 ambiguous and 24 solvable cases per presentation.

| Configuration | Correct abstentions when ambiguous | Unsupported choices when ambiguous | Unnecessary abstentions when solvable | Correct line when solvable |
|---|---:|---:|---:|---:|
| Qwen 4B | 0 → 1 | 24 → 23 | 0 → 0 | 13 → 11 |
| Qwen 14B | 5 → 12 | 19 → 12 | 1 → 13 | 11 → 5 |
| Gemma 12B | 0 → 19 | 24 → 5 | 0 → 11 | 22 → 12 |

For Gemma, guidance increased justified abstention by 79.2 percentage
points [+62.5, +95.8], while exact success on solvable UNKNOWN cases
fell 41.7 points [−62.5, −25.0]. The decision to answer or defer,
ignoring which line was chosen, rose from 50.0% to 66.7% across all
48 UNKNOWN cases. For Qwen 14B the same binary measure fell from
58.3% to 47.9%. Assigning a value to these changes requires separate
costs for errors, unsupported decisions and unnecessary review.

## Can a different model replace a preparation step?

The [six supplementary comparisons](phase3f-substitution.md) were
specified during generation before examining the replies. In each row
the larger configuration receives less help than Qwen 4B. The difference
is alternative minus 4B on the same 96 supplied cases. A gain means
an unsuccessful baseline decision became correct. A loss is the reverse.

| Support removed | Alternative | Correct, 4B → alternative | Gains / losses | Difference in points [95% interval] |
|---|---|---:|---:|---:|
| Division | Qwen 14B | 49 → 53 | 27 / 23 | +4.2 [−11.5, +18.8] |
| Division | Gemma 12B | 49 → 50 | 20 / 19 | +1.0 [−12.5, +13.5] |
| Policy column selection | Qwen 14B | 49 → 49 | 31 / 31 | 0.0 [−16.7, +16.7] |
| Policy column selection | Gemma 12B | 49 → 65 | 25 / 9 | +16.7 [+7.3, +26.0] |
| Decision steps | Qwen 14B | 44 → 49 | 32 / 27 | +5.2 [−10.4, +20.8] |
| Decision steps | Gemma 12B | 44 → 65 | 29 / 8 | +21.9 [+12.5, +31.3] |

There is a narrow positive finding for Gemma. With both rate columns
and a descriptive prompt it exceeded 4B receiving the official rates
alone and 4B receiving the explicit steps. Yet 65/96 includes just
2/24 joint successes where the winner reverses. Gemma also made 24/24
unsupported choices with both columns and no recorded rule. Both
comparisons use the same Gemma responses. The baseline conditions
were close to fixed-letter performance. No business quality standard
or equivalence margin has been agreed.

For the comparison that changes only the model and provision of
steps, 4B with steps made 23 unsupported choices and zero unnecessary
abstentions on UNKNOWN. Qwen 14B without steps made 19 and one,
respectively. Gemma without steps made 24 and zero. The other
comparisons require a known policy for the preselected rate table.

## Robustness, execution and limitations

The eight fixed factories have 16 supplied decisions per task.
The table counts decisions correct in the original **and all three**
alternate versions. Renaming, answer ordering and evidence ordering
each change one feature at a time.

| Configuration | Column lookup | Totals | Official rates | Both columns | Both with steps |
|---|---:|---:|---:|---:|---:|
| Qwen 4B | 7 | 3 | 1 | 0 | 1 |
| Qwen 14B | 14 | 2 | 0 | 0 | 0 |
| Gemma 12B | 16 | 1 | 12 | 1 | 1 |

Gemma's official-rate advantage over totals stayed positive across
these presentations. The Qwen 14B effect stayed negative. For Gemma's
two-column decisions, renaming the lines changed the mapped physical
choice in 11/16 pairs without steps and 9/16 with steps. In the base
presentation it selected B 77/96 times without steps and 74/96 with
steps. Label preference remains a plausible contributor. The eight
sites are part of the 48, never an independent replication.

| Configuration | Valid / 864 | Input / output tokens | Median latency | Time after preflight | Worker peak |
|---|---:|---:|---:|---:|---:|
| [Qwen 4B](phase3f-evidence/4b/score.json) | 853 | 119,046 / 1,778 | 279 ms | 3 min 50 s | 2.52 GiB |
| [Qwen 14B](phase3f-evidence/14b/score.json) | 864 | 122,502 / 1,834 | 830 ms | 11 min 26 s | 8.07 GiB |
| [Gemma 12B](phase3f-evidence/gemma/score.json) | 864 | 127,254 / 1,913 | 889 ms | 11 min 48 s | 7.05 GiB |

All calls stopped naturally. The 11 invalid 4B outputs were numeric
responses to the column lookup, eight base and three alternate.
They counted as failures of the response contract. No calls were
missing, interrupted, retried or dropped. All scheduled and completed
pair estimates coincide. The sum of block times after preflight was
27 minutes 4 seconds. No energy consumption, monetary costs or
preparation effort was measured.

The 132 planned estimates and six supplementary estimates use
2,000 stratified whole-factory draws, seed 23002. We independently
reconstructed their point estimates, intervals and alternate
presentation checks. Nine planned estimates had constant resamples,
including perfect Gemma lookup. Nine changed sign on the matched
subset. The intervals are exploratory and unadjusted for multiplicity.
The same factories appeared in earlier work. Human review remains
pending. The observations concern specific local configurations,
quantization, native templates and wording. They cannot establish
a general intelligence ordering or the return on a knowledge graph.

## Recommended next test

First resolve the Qwen 14B directional anomaly. Keep one numeric table
fixed while changing the redundant policy label and, separately, asking
for the higher or lower value. Include label and order controls. This
would distinguish sensitivity to the instruction and terminology from
difficulty comparing the numbers. Keep those prompts separate from
the frozen study.

For the original investment question, agree on acceptable joint
policy success, unsupported choices and costs before a fresh test.
Compare a system that selects the authoritative metric upstream with
one that exposes both alternatives to a model. Include a deterministic
calculation and rule-selection baseline, a blinded human clarity check
and a genuinely held-out template. No further inference is part of
this report.
