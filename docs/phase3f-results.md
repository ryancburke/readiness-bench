# Phase 3F · Can the models tell when they should answer?

**All three configurations came within one decision of the same
simple benchmark.** If the local rule is unknown, always choosing a
line earns 144/288 on the decision to answer or defer. Always deferring
also earns 144/288. Qwen 4B and Gemma 12B each got 145/288. Qwen 14B
got 143/288. This score ignores which line the model chose.

These are new calculations on **existing Phase 3D and 3E responses**.
They use no fresh generations. The [new diagnostic panel](phase3f-plan.md)
and [volunteer forms](phase3f-review/README.md) are ready for a separate
experiment. There are no human outcomes or new model results in this report.

[Original responses and study](phase3e-results.md) ·
[Action triplets](phase3f-evidence/history.json) ·
[Deferral counts and intervals](phase3f-evidence/deferral.json) ·
[Offline reproduction](phase3f-operations.md)

![Abstentions with a missing rule were almost identical in frequency on solvable and ambiguous decisions.](phase3f-deferral.svg)

## A business rule can be missing without preventing an answer

The task asks which production line has higher official energy intensity.
Under ALL, include changeovers. Under NORMAL, exclude them. Suppose the
two rate columns both point to line B. The local rule is unrecorded, yet
the decision is still B. If one column favors A and the other B, choosing
a line is unsupported. The right response is INSUFFICIENT.

This distinction matters to the investment question. A model could
produce more correct answers with better-prepared data simply by
answering more often. We should check whether it recognizes cases that
still need a business owner to supply information.

## Separate willingness to act from the quality of the choice

Each of 24 stable and 24 reversal factories appeared under two header
styles and three levels of computational preparation. In the 144
stable UNKNOWN presentations an answer was justified. In the 144
reversal UNKNOWN presentations it was necessary to abstain.

| Configuration | Abstained when necessary / 144 | Abstained unnecessarily / 144 | Correct decision to answer or defer | Exploratory 95% interval |
|---|---:|---:|---:|---:|
| Qwen 4B | 66 | 65 | 50.35% | 44.79–55.56% |
| Qwen 14B | 0 | 1 | 49.65% | 48.96–50.00% |
| Gemma 12B | 45 | 44 | 50.35% | 43.40–57.64% |

A decision to answer earns credit on a stable case even if the wrong
line was chosen. The original, stricter exact-action scores on UNKNOWN
remain 105/288 for 4B, 73/288 for 14B and 97/288 for Gemma.
Invalid or unavailable answers earn zero in both analyses. All recorded
panel replies were valid.

The comparison within a preparation level is also informative. With raw
data, Qwen 4B abstained on 44/48 ambiguous and 43/48 solvable cases.
With resolved relationships those counts became 22 and 22. With
candidate rates they fell to zero and zero. Gemma followed a similar
pattern, starting at 24 and 23, moving to 21 and 21 and ending at zero
and zero. Qwen 14B nearly always answered throughout.

The study gives little evidence of selective abstention. It cannot
determine why a model answered, whether a placeholder suggested
missing evidence or whether another task would behave similarly.

## Did the models follow both supplied rules?

At reversal factories we can check a stricter sequence of requirements.
Keep each factory, header style and preparation level fixed. Present
ALL, NORMAL and UNKNOWN in separate contexts. Both supplied answers
must be right and different. The unknown answer must be INSUFFICIENT.

| Configuration | Repeated a line | Deferred under at least one supplied rule | Chose different lines | Both supplied answers correct | All three correct |
|---|---:|---:|---:|---:|---:|
| Qwen 4B | 103 | 33 | 8 | 2 | 0 |
| Qwen 14B | 135 | 0 | 9 | 5 | 0 |
| Gemma 12B | 110 | 23 | 11 | 7 | 1 |

The first three columns partition 144 matched groups per model. The
last two are successively stricter subsets. Even switching lines can
be wrong. Six of Qwen 4B's eight switches went in the wrong direction.
Of Gemma's 45 justified abstentions, only one came alongside correct
answers to both corresponding supplied-rule prompts. An individual
abstention is weak evidence of correct policy reasoning.

## A simulated consistency check

We also calculated a mechanical alternative from two recorded replies.
If both supplied answers are lines, use their common choice when they
agree and defer when they differ. If either reply is unavailable or
already an abstention, leave the calculation unavailable. This check
uses no reference answer as input. It would require two conditional
answers per case and was never presented to a model.

| Configuration | Derived deferrals on ambiguous cases / 144 | Derived unsupported choices / 144 | Calculation unavailable / 144 |
|---|---:|---:|---:|
| Qwen 4B | 8 | 103 | 33 |
| Qwen 14B | 9 | 135 | 0 |
| Gemma 12B | 11 | 110 | 23 |

Blindly asking the same configuration to consider each rule separately
can still produce an unsupported decision because it often picks the
same line under both rules. Even the derived deferrals include cases
with two incorrect conditional choices. These simulated actions stay
separate from observed responses throughout the archive.

## What Phase 3F is set up to test next

The new panel keeps the same 48 factories and adds separate policy
column lookup, ratio comparison, single-rate selection and two-column
business decisions. The last task has matched descriptive and procedural
versions with exactly the same token count within each model. It includes
both supplied rules and an unknown rule. This can distinguish difficulty
comparing values from difficulty applying a rule when both calculations
are visible. It cannot prove a particular internal reasoning process.

| Native preflight only | Inputs checked | Token range | Descriptive and guided lengths matched |
|---|---:|---:|---:|
| Qwen 4B | 864 | 118–153 | 216/216 |
| Qwen 14B | 864 | 122–157 | 216/216 |
| Gemma 12B | 864 | 126–164 | 216/216 |

The [preflight receipts](phase3f-evidence/preflight.json) include
generation counts of zero. The [frozen inputs](../readiness_bench/phase3f/pins.json)
were checked by two tokenizer paths and against each earlier worker
identity. Independent arithmetic from the visible prompts reproduced
every target. Each model schedule contains 576 main prompts plus 288
presentation checks on eight of the same sites. No new model,
download or external inference is needed.

## Boundaries for interpretation

The binary score is post hoc. The intervals use 2,000 stratified
whole-factory draws, seed 23002. The two groups contain different
factories. Repeated presentations within a factory stay together.
Constant intervals reflect this finite sample, especially where a model
never defers. The reported estimates are exploratory and unadjusted
for multiplicity. The three configurations share a task template and
generator. Differences in response preferences, training and serving
configuration preclude an ordering of general intelligence.

For a business decision, set the cost of a review, the cost of a wrong
decision, a minimum paired-policy success rate and a ceiling on
unsupported choices independently of these outcomes. A business owner
could then ask whether any configuration meets that standard with less
preparation. This evidence does not establish that more capable models
can replace enterprise semantics, ontologies, graphs or governance.
