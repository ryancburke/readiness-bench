# Phase 3G · Why did Qwen 14B choose the smaller number?

**Changing a redundant policy word was enough to reproduce the failure
on a different set of numbers.** On the original 48 NORMAL tables,
Qwen3-14B found the higher value 24 times with ALL on the policy line
and twice with NORMAL. On the other 48 tables, the same wording change
took it from 20 correct to one. The business decision and the two
displayed numbers stayed fixed within each pair.

The comparison also exposed a second problem. With ALL the model often
chose the first row. With NORMAL it almost always chose the smaller
number, including when asked for the higher one. **Neither wording
produced a dependable comparison.** This explains why the apparent
disadvantage of preparing rates in [Phase 3F](phase3f-live-results.md)
is poor evidence for reducing preparation. All original scores stand.

[Design frozen before generation](phase3g-plan.md) ·
[Scores and paired estimates](phase3g-evidence/14b/score.json) ·
[Exact repeats](phase3g-evidence/repeats.json) ·
[Offline replay](phase3g-replay.md) ·
[Proposed L0–L5 experiment](phase3g-readiness-map.md)

![With NORMAL the model picked the smaller rate twice on 93 of 96 tables. With ALL it did so on 52.](phase3g-direction.svg)

## A concrete example

Factory 1 had the following already-filtered rates in one presentation.

| Line | kWh/kg |
|---|---:|
| A | 1.011 |
| B | 0.706 |

| Policy line | Asked for higher, correct A | Asked for lower, correct B |
|---|---|---|
| ALL | A | B |
| NORMAL | B | B |

These are [recorded replies](phase3g-evidence/14b/responses.jsonl)
147, 98, 406 and 353, using one-based row numbers. This illustration
was selected after analysis. Each request started fresh. The prompt
said the rates included only eligible runs for the local rule. Both
policy definitions remained visible. With one number per line there
was nothing to filter, divide or look up.

For each historical rate table we asked about a hypothetical factory
reporting those values under each named policy. Changing the displayed
word was an intervention on the prompt. Applying a different policy to
the original factory's raw records would generally change its numbers.

## The paired results

Every row uses 48 factories. The first column says which historical
filter produced the table. The other columns vary only the displayed
cue or requested direction. Counts represent correct responses.

| Source of numbers | Higher with ALL | Higher with NORMAL | Lower with ALL | Lower with NORMAL | Both right with ALL | Both right with NORMAL |
|---|---:|---:|---:|---:|---:|---:|
| ALL | 20 | 1 | 40 | 48 | 12 | 1 |
| NORMAL | 24 | 2 | 40 | 48 | 16 | 2 |
| **Both sets, out of 96** | **44** | **3** | **80** | **96** | **28** | **3** |

**Primary diagnostic.** On the original NORMAL tables, changing the
displayed cue from ALL to NORMAL lost 22 correct higher answers and
gained none. The paired change was **−45.8 percentage points** with a
descriptive 95% interval of **[−58.3, −31.3]**. On the ALL tables it
lost 19 and gained none, **−39.6 points [−54.2, −25.0]**. Across the two
tables per factory, eight factories lost both answers, 25 lost one and
15 lost neither.

| Change from ALL to NORMAL, averaged across both sets of numbers | Change in points | 95% factory interval |
|---|---:|---:|
| Correct when asked for higher | −42.7 | [−52.1, −33.3] |
| Correct when asked for lower | +16.7 | [+9.4, +25.0] |
| Correct on both directions on the same table | −26.0 | [−35.4, −16.7] |
| Change for lower minus change for higher | +59.4 | [+44.8, +74.0] |

Changing the word gained 16 lower answers and lost none. A study asking
only for the lower number would have reported 96/96 for NORMAL. In 93
of those cases Qwen selected that same smaller number even when the
instruction reversed. Across the 96 ALL pairs it chose the smaller number
twice on 52 and the larger twice on 16. The remaining 28 were correct
both ways. Neither cue yielded a pair with both directions reversed.

### How much did the numbers matter?

The observed difference in higher accuracy between the two historical
combinations was −37.5 points, reproduced exactly here. Averaging over
the two possible orders of changing word and table splits it into

| Contribution to higher accuracy | Points | 95% factory interval |
|---|---:|---:|
| Change the displayed cue at fixed numbers | −42.7 | [−52.1, −33.3] |
| Change the numeric table at fixed cue | +5.2 | [−5.2, +15.6] |

The difference between the two cue effects was −6.3 points [−27.1, +14.6].
The arithmetic split depends on the weighting scheme. The table effect
is imprecise and includes every change in the values and winner. Similar
cue effects on both sets of numbers help isolate the prompt sensitivity.
We cannot exclude effects of numeric difficulty or tell whether NORMAL
discourages higher choices, ALL encourages them, or both. A neutral
comparison was outside the frozen design.

## Row position is a separate warning

With ALL, the model chose the first row on **84/96** higher questions,
while selecting A and B 48 times each. An equal split between letters
can hide reliance on presentation. A descriptive breakdown after scoring
showed 40/48 correct when the larger number came first and 4/48 when it
came second. With NORMAL the corresponding counts were 3/48 and 0/48.

The planned robustness check used eight of those same factories, each
with two numeric tables. Entries count how often the physical choice
changed relative to the original presentation, out of 16. Swapping names
is undone before counting changes.

| Request and cue | Rename lines | Reorder options | Reverse rows |
|---|---:|---:|---:|
| Higher, ALL | 2 | 2 | **14** |
| Higher, NORMAL | 0 | 0 | 2 |
| Lower, ALL | 5 | 5 | 6 |
| Lower, NORMAL | 0 | 0 | 0 |

Under ALL, reversing rows left higher accuracy at 7/16 in both versions,
even as 14 choices changed. Under NORMAL, the lower response was correct
on all 16 tables in each of the four versions. The higher cue effect
was negative in all four matched presentations, ranging from −43.8 to
−31.3 points. The estimated numeric-table effect changed sign. These
are sensitivity checks on eight factories, with no new independent sites.

## Evidence and limits

- **576 real local generations** on the existing MLX Qwen3-14B 4-bit
  snapshot in non-thinking mode. The 384 base and 192 alternate calls
  are stored separately from prior results. Of these, all 144 deliberately
  repeated prompts matched 3F on native inputs, exact output text, stop and
  output token count. They provide a reproducibility check on the same
  model and factories. No training or inference used an earlier answer.
- Every input used 124 native tokens. All 576 responses were valid line
  choices with natural stops. No abstentions, missing calls, retries or
  failures. Completed and all-scheduled analyses agree. Total tokens
  were 71,424 input and 1,152 output, with 701 ms median latency,
  405.425 seconds after preflight and 8.01 GiB peak worker memory.
- The raw SQLite ledger passed integrity and checksum checks. Independent
  tokenisation verified the receipts and output lengths. Rejoining the
  dated meter readings verified all displayed rates and orderings.
  Recalculation from the raw replies reproduced all 19 paired estimates,
  intervals and matched checks. Both Python versions reproduced the
  archived score and repeat comparison byte for byte.
- Intervals use 2,000 whole-factory resamples retaining 24 stable and 24
  reversal factories, seed 23002. Results are exploratory, selected after
  the earlier anomaly, with no correction for multiple comparisons.
  Repeated prompts across a single template cannot support broad
  generalisation. Independent human review is pending.

## Implication for the original question

The model could choose the smaller number consistently in this setting
yet often failed to follow the requested direction. We learned which
changes alter its behaviour. We cannot identify an internal reasoning
mechanism, generalise to another model or infer a return on semantic
engineering. The single-rate task has already delegated the hard
enterprise work of joining, filtering and calculating to software.

For the next study, keep the business decision fixed and test whether a
less prepared system can meet **both an absolute decision standard and
a comparison margin** at lower total cost. Check that the result survives
equivalent vocabulary, row and answer ordering, and controlled question
reversals. The [L0–L5 map](phase3g-readiness-map.md) separates information,
presentation, governance, computation and graph access.
