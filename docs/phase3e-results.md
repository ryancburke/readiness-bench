# Phase 3E · Can a different model replace preparation?

**On this task, switching to Gemma 3 12B did not make up for removing
the preparation given to Qwen 4B.** On the same supplied-policy cases,
Gemma with coded raw records got 37/96 correct. Qwen 4B with named
columns, resolved lines and both candidate rates got 57/96. Switching
configurations gained 12 correct decisions and lost 32. The difference
was **−20.8 percentage points** [−35.4, −7.3]. Against prepared Qwen
14B (49/96), Gemma on coded raw records gained 18, lost 30 and scored
**−12.5 points** [−27.1, +2.1]. This second comparison is inconclusive.

Gemma itself scored 62/96 with named columns and rates. Most of the
improvement from doing the calculations came from choosing a line more
often. **When the rule was missing and could change the winner, all three
models made an unsupported choice on every case with rates.**

[Plan frozen before inference](phase3e-plan.md) ·
[Paired comparisons](phase3e-evidence/comparison.json) ·
[Offline replay](phase3e-operations.md) · [Qwen study](phase3d-results.md)

![All three models always chose a line when shown both candidate rates, including when the rule was missing and either line could win.](phase3e-outcomes.svg)

## What was held constant

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

Gemma received the unchanged [Phase 3D panel](phase3d-plan.md). The same
48 synthetic factories appeared in 18 conditions each, plus 432 alternate
presentations on eight of those factories. The 864 base responses supply
the accuracy estimates. The alternates test sensitivity. The effective
unit for intervals is the factory.

- **Semantics.** Replace coded headers with meaningful names. A full
  field key stays visible in both versions.
- **Computation.** Start with raw records and dated assignments, then
  identify the physical line for each run, then also supply both
  candidate intensities for each line. Keep all source data visible.
- **Policy.** ALL includes every run. NORMAL excludes changeovers.
  UNKNOWN withholds the local rule. If the two rules imply different
  winners, only INSUFFICIENT is justified. Otherwise choose the same
  winning line. The missing rule matters on exactly 24 factories.

The question, metric, procedural guidance and valid responses stay fixed.
The design balances the two winners, first displayed line and all six
answer orders. A fixed letter scores 50% when a rule is supplied.
Each configuration received identical user text and its own native
chat template. The old Qwen responses were re-scored offline.

## What changed for Gemma

Each row pools both schemas and both supplied policies. Abstention
counts as unsuccessful here because the evidence is sufficient.

| Preparation | Correct / 192 | Wrong line | Abstained | Correct among line choices |
|---|---:|---:|---:|---:|
| Raw | 85 (44.3%) | 64 | 43 | 57.0% |
| Resolved lines | 78 (40.6%) | 70 | 44 | 52.7% |
| Resolved lines and rates | 117 (60.9%) | 75 | 0 | 60.9% |

**The 32 additional correct decisions came from two sources.** Of 43
original abstentions, 25 became correct choices and 18 became wrong
choices. Among the 149 cases where Gemma already chose a line, it
fixed 21 errors and introduced 14. That leaves seven additional
correct choices on the same answered cases. The conditional percentages
in the last column use different denominators.

A simple cost illustration helps interpret the trade. Rates saved 43
deferrals but added 11 wrong decisions. If correct decisions cost zero,
errors have a common cost and every deferral incurs a review cost, the
preparation saves operating cost on these 192 cases only if a review
costs more than 11/43 (25.6%) of an error, before any preparation cost.
This retrospective calculation excludes cases with missing rules.
The project has no measured business costs or agreed decision thresholds.

**Named headers also changed coverage.** Across the three computation
levels, Gemma went from 122 to 158 correct out of 288. Unnecessary
abstentions fell from 69 to 18, while wrong choices rose from 97 to
112. Of the original abstentions, 30 turned into correct decisions
and 22 into errors. One wrong answer became an abstention. Among
decisions answered both ways, 23 errors were corrected and 17 introduced.
The semantic effect therefore includes a change in willingness to answer.

### All Gemma base cells

Each entry is correct actions out of 48. The last two columns split
UNKNOWN by whether the answer is identifiable, out of 24 each.

| Headers and calculations | ALL | NORMAL | UNKNOWN | Correct line when stable | Correct abstention when ambiguous |
|---|---:|---:|---:|---:|---:|
| Coded, raw | 17 | 20 | 20 | 4 | 16 |
| Coded, resolved | 14 | 16 | 17 | 3 | 14 |
| Coded, rates | 26 | 29 | 14 | 14 | 0 |
| Named, raw | 25 | 23 | 15 | 7 | 8 |
| Named, resolved | 25 | 23 | 15 | 8 | 7 |
| Named, rates | 32 | 30 | 16 | 16 | 0 |

## Did the models follow the business rule?

On the 24 reversal factories, the correct line changes when the local
rule changes. Each contributes six paired presentations, two schemas
by three calculation levels. The third prompt withholds the rule.

| Configuration | Both supplied answers correct / 144 | All three actions correct / 144 | Same line under both rules / 144 | Unsupported when ambiguous / 144 |
|---|---:|---:|---:|---:|
| Qwen 4B | 2 | 0 | 103 | 78 |
| Qwen 14B | 5 | 0 | 135 | 144 |
| Gemma 12B | 7 | 1 | 110 | 99 |

Gemma's gain with rates was concentrated where the rule **did not change
the winner**. It went from 44 to 70 correct out of 96 supplied-rule
presentations at stable factories, compared with 41 to 47 out of 96 at
reversal factories. At reversal factories it got both supplied answers
right on 3/48 pairs with raw records, 1/48 with resolved lines and 3/48
with rates. An always-same-line response solves one side of each pair.

Under UNKNOWN, Gemma made 24, 27 and 48 unsupported choices out of 48
ambiguous presentations at successive preparation levels. On solvable
UNKNOWN cases it got 11, 11 and 30 right out of 48. The raw abstention
counts on ambiguous and solvable UNKNOWN cases were nearly identical
(24 and 23). Abstention alone gives weak evidence of detecting a
missing business rule.

## Does the benefit of preparation vary by model?

Paired changes in accuracy, in percentage points. The first four rows
use supplied rules. The last row compares the average supplied score
with UNKNOWN across all conditions. Supplying the rule can change the
justified action, especially where abstention would otherwise be correct.

| Change | Qwen 4B | Qwen 14B | Gemma 12B | Gemma exploratory 95% interval |
|---|---:|---:|---:|---:|
| Named minus coded headers | −3.5 | +1.7 | +12.5 | +6.3 to +18.8 |
| Resolved lines minus raw | +12.5 | −1.6 | −3.6 | −10.4 to +3.1 |
| Rates minus resolved lines | +17.2 | +1.0 | +20.3 | +12.5 to +28.1 |
| Rates minus raw | +29.7 | −0.5 | +16.7 | +8.9 to +25.0 |
| Supplied minus unknown policy | +4.2 | +24.5 | +14.9 | +6.9 to +21.9 |

**Configuration matters.** The header gain was 16.0 points larger for
Gemma than Qwen 4B [6.9, 25.0] and 10.8 larger than Qwen 14B [1.7, 19.4].
The full computation gain was 13.0 points larger for Qwen 4B than Gemma
[1.6, 23.4], but 17.2 larger for Gemma than Qwen 14B [6.3, 28.6].
Qwen 14B chose A on 517 of 576 supplied cases. A small observed benefit
can reflect a persistent response preference.

### Counterbalanced presentation checks

Gemma chose B on 307 supplied base cases, A on 182 and INSUFFICIENT
on 87. On the fixed eight sites, 96 supplied decisions each have three
alternate versions. The following comparisons map renamed lines back
to their original identities. A change includes moving to or from
abstention.

| One change from base | Same line | Both abstain | Action changed | Both correct |
|---|---:|---:|---:|---:|
| Rename lines A and B | 29 | 9 | 58 | 21 |
| Swap A and B in answer list | 43 | 9 | 44 | 30 |
| Reverse assignment and rate groups | 51 | 8 | 37 | 31 |

Gemma got 51/96 right in the base presentation on those eight sites,
47 after line renaming, 47 after option reordering and 42 after
evidence reordering. Just **7/96** were correct in all four versions.
The corresponding counts were 2 for Qwen 4B and 0 for Qwen 14B.

Gemma's named-header gain stayed positive (+14.6 to +18.8 points)
and its rates versus raw gain ranged from +3.1 to +34.4 across the
four presentations on those same sites. The Qwen 4B minus Gemma
difference in computation gains changed from +15.6 points on base
to −12.5 with options reordered. This weakens a simple size-based
interpretation. The subset is small and deliberately balanced.

## Calibration and label checks run first

The [72 controls](phase3e-evidence/interface/score.json) used the
shipping problems from the earlier work. Gemma passed the existing
last-32 format screen with 12 valid natural stops, 3/3 copies and
2/3 simple comparisons. It got just 1/6 ratios right. Moving the
instruction to the start yielded 7/12 overall instead of 6/12.
Raising the cap to 128 changed neither score. In the separate JSON
arm nine replies used Markdown fences and were retained as invalid.
The other three were correct. The panel uses plain labels.

| Configuration | Last-32 correct / 12 | Swap correct / 12 | Same physical choice / 4 decisive pairs | Both correct / 4 | Unsupported / 4 ambiguous |
|---|---:|---:|---:|---:|---:|
| Qwen 4B | 7 | 3 | 1 | 0 | 4 |
| Qwen 14B | 8 | 3 | 3 | 0 | 2 |
| Gemma 12B | 6 | 3 | 1 | 0 | 4 |

Gemma chose B on seven of eight decisive swap prompts. Its one
consistent physical choice was wrong both times. The ratio and swap
warnings limit interpretation. We kept the prompt, decoding,
denominators and benchmark unchanged.

## Execution and checks

The [Gemma 3 12B Instruct text-only 4-bit MLX snapshot](../readiness_bench/phase3e/pins.json)
was downloaded and checked locally. Plan and implementation commit
`064dc7c` preceded model generation. The [controls](phase3e-evidence/interface/)
were recorded in `752c5e3` before panel inference. The main
[recordings](phase3e-evidence/panel/) and comparisons are in `a28a347`.
No model weights are committed.

| Gemma block | Calls | Input tokens | Generated tokens | Elapsed after preflight | Worker peak |
|---|---:|---:|---:|---:|---:|
| Controls | 72 | 9,151 | 326 | 59.6 s | 7.11 GiB |
| Panel | 1,296 | 463,014 | 3,444 | 33 min 37 s | 7.33 GiB |

The Apple M4 Pro worker passed the network and file isolation checks.
All 1,368 generations stopped naturally. No retries, missing calls or
transport failures. All panel replies were valid. All-scheduled and
completed-pair results coincide. The median panel latency was 1.54 s.
Native chat receipts matched an independent tokenizer pass for every
call. Within matched Gemma prompts the rates condition removed four
tokens and UNKNOWN added one. Other matched changes preserved length.
These two confounds remain because we kept the user text frozen.
The interpretation of uncomputed markers is also unresolved.

Independent checks used the raw SQLite ledgers, reconstructed every
answer from the visible prompts, verified token counts and reproduced
both sets of 43 paired estimates, matched-subset checks and intervals.
Python 3.12 and 3.15 reproduced the same archival comparison.
The intervals use 2,000 stratified whole-factory resamples, seed 23002.
None was constant. They are exploratory, unadjusted for multiplicity and
conditional on one generator, template and model configuration per run.

## Implication for the original question

There is evidence of different responses to preparation. We cannot
infer a general capability ordering from model size or these three
configurations. These observations cannot establish what investment
in enterprise semantics, ontologies or knowledge graphs is justified.
The headers always had a dictionary, the rates were provided directly,
and this panel used no graph, retrieval tool, varied procedural guidance
or frontier model. No acceptable accuracy, safety or equivalence margin
was set. Independent human review is pending.

**Recommended next review.** Give volunteers blinded cases that differ
only in whether the local rule selects a unique winner. Include raw
placeholders and filled rates. Check which evidence they consider
missing and whether they can justify both counterfactual answers.
Before further inference, agree on the cost of deferral versus error,
a minimum paired policy success rate and a ceiling on unsupported
choices. A fresh, preregistered replication could then separate rule
selection from arithmetic and test whether a model meets those
requirements with less preparation. This study stops here.
