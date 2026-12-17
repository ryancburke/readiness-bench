# Phase 2B findings · measurement validation

**Keep the benchmark in diagnostic review.** Only one of the four prespecified
shortcut comparisons met its criterion after matching decision margins. The
instrument catches specific mistakes, but the new challenge cannot support a
general claim of shortcut resistance. All measurements below concern synthetic
sites and deterministic programs. No model was run.

[Study plan](phase2b-plan.md) · [Blinded review](phase2b-review/README.md) ·
[Offline reproduction](../README.md) · [Versioned settings](../readiness_bench/validation/phase2b-v1.json)

## What was held constant

The design was committed in `4052bf0` before drawing seeds 22001–22005.
Both earlier manifests matched. The 1,920 new sites share no measurement
sets with the 990 previous sites or one another, even ignoring row order
and line names. Each new site contributes 48 exact prompts and 48 separate
totals prompts. Eight conditions cross three orders and two label assignments.
The independent unit is the underlying site. The 184,320 requests include
dependent presentations of the same evidence.

| Sample | Sites | Gap ≤0.02 | Gap >0.02 to 0.06 | Gap >0.06 | Median assigned gap |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unfiltered | 640 | 73 | 156 | 411 | 0.08978 |
| Matched | 640 | 121 | 197 | 322 | 0.06064 |
| Challenge | 640 | 121 | 197 | 322 | 0.06035 |

Gaps are absolute differences in kWh/kg. Matched and challenge cases share
both policy bins, stratum, rule assignment and winner orientation. All 640
pairs met the strict 0.01 caliper. Mean absolute discrepancies were 0.00342
under all runs and 0.00321 excluding changeovers. Maxima were 0.00935 and
0.00973 respectively. Exact fractions are in `reports/matches.csv`.

The unfiltered arm preserves the original numerical envelope and block
balance without a margin or shortcut filter. Its different margin mix
explains why it should remain a separate reference. Matching controls two
important properties while leaving other differences in the selected rows.
The common-support limits truncate extreme cases. All three samples use a
single synthetic template. None establishes deployment prevalence.

## Which shortcuts became less reliable?

The primary comparison uses the supplied rule and 640 distinct sites per arm.
Each cell counts correct selections. The reduction is matched minus challenge,
in percentage points. The prespecified criterion required at least five points
pooled and a positive reduction in at least four of five seeds.

| Shortcut | Unfiltered | Matched | Challenge | Reduction | Positive seeds | Result |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Unweighted mean | 522 | 510 (79.69%) | 457 (71.41%) | 8.28 | 5 | Pass |
| Total energy | 447 | 405 (63.28%) | 400 (62.50%) | 0.78 | 3 | Below criterion |
| Lowest eligible production | 401 | 384 (60.00%) | 358 (55.94%) | 4.06 | 3 | Below criterion |
| More energy digits across raw rows | 274 | 230 (35.94%) | 215 (33.59%) | 2.34 | 3 | Below criterion |

- **Mean.** The differences ranged from 7.03 to 10.16 points across seeds.
  The matched control alone was correct on 131 pairs and the challenge
  alone on 78. Within the widest band the reduction was only 2.48 points.
- **Energy.** Comparing unfiltered with challenge gives 47 fewer successes,
  whereas comparing matched with challenge gives five. In Phase 2A the
  analogous reduction was 6.88 points. Multiple design features changed,
  so this does not isolate a causal effect of margin matching.
- **Production.** The reduction was 8.75 points on stable cases and
  −0.63 points on reversals. In the closest band the shortcut gained 7.44
  points on the challenge. One pooled difference hides this variation.
- **Energy digits.** The cue counts the digits across all raw measurements
  of energy separately by line. It abstains on ties. The matched set had
  230 correct, 162 wrong and 248 ties. The challenge had 215 correct,
  210 wrong and 215 ties. Conditioning on non-ties changes the comparison
  to 58.67% versus 50.59%. A hypothetical half credit for each tie gives
  55.31% versus 50.39%. Both are post-hoc diagnostics. The original
  full-denominator comparison stands.

All eight construction targets had at least one strictly wrong line in
every 16-site challenge block. This necessary coverage can coexist with
small pooled effects because each block mixes different focuses, rule
assignments and incidental agreements. Higher energy and lower production
together mathematically imply a higher ratio. Both rules cannot be strictly
wrong on the same eligible rows. Inverting one cue can give another cue an
advantage.

Secondary reductions were 12.03 points for peak intensity, 9.84 for the
smallest raw production value, 5.94 for the largest raw energy value and
1.72 for fewer production digits. Treat these as descriptive. The full
`comparisons.csv` includes the numbers of discordant pairs, seeds, bands,
strata and targeted subsets. Its rows overlap.

## Same evidence, different presentation

After mapping swapped labels back to physical lines, the exact calculation
never changed a choice under the six presentations. Every reconstructed
decision agreed across layout and guidance variants. The deterministic
programs decode both encodings and ignore guidance by design.

On the supplied challenge cases, reversing row order changed **377 of 640**
physical choices for the last eligible line. Its score went from 348 to 323
correct. A fresh shuffle changed 299 choices. Always choosing A scored 320
both before and after the label exchange, even though its selected physical
line changed 640 times. An accuracy delta alone misses those instabilities.

The cue audit reuses the Phase 2A training rule. For each held-out seed,
estimate a modal label by cue and policy presence using the other seeds.
Break ties lexicographically and fall back to visibility alone for unseen
cells. Keep each site and its match in the same fold. The baseline uses
all layouts and guidance levels in the original order and orientation.
The controlled order comparisons use one representative per site because
the programmed answers were verified identical across those four cells.
No trained lookup enters prediction.

- The original Phase 2A last-line flag did not clear the new threshold in
  the baseline audit. Exact character length gave 50.00%, 49.69% and 45.78%
  on supplied cases in unfiltered, matched and challenge arms.
- **One baseline nuisance flag** concerned normal/changeover row sequence
  on stable hidden matched sites. Accuracy was 57.19%, including 104 unseen
  sequences among 320 sites. The sequence alone carries no line name.
  Across 50 additional reshuffles of fixed sites the median fell to 49.84%.
- Four controlled flags include that case, its reversal and an unfiltered
  supplied signal with swapped labels in both orders. The swapped signal
  reached 56.88% with a 50.47% reshuffle median. Reversing every sequence
  is a bijection of lookup categories, so the duplicate flags are dependent.
  Lexicographic fallback can change performance under relabeling.
- **27 numeric feature-by-task flags** remained on baseline presentations,
  including four in the challenge. On stable hidden sites the digit-count
  association reached 64.38% unfiltered, 57.50% matched and 53.44% challenge.
  This slice assumes knowledge of solvability. A trained majority table
  differs from the direct digit rule, which declines ties.

The reshuffles and tie analyses are exploratory. Keep the original schedules
unchanged. Sparse categories, multiple checks and chance associations limit
the interpretation of the flags. No detected flag does not rule out compound
shortcuts, label preferences or tokenizer effects.

## Numerical validity and abstention

Each contract has 92,160 unique prompts. The exact parser interprets one
prompt at a time. The separate structured control reads CSV directly and
computes totals and winners from visible rows. Its response is checked by
the frozen totals-v1 grader against independent SQLite and Python arithmetic.
The grader can reuse a check only for identical submitted strings on the same
site, visibility and label mapping. All clean controls agreed on actions and
all required totals. That verifies implementation consistency. It cannot
establish which operations a future model actually performed.

The fault audit uses 1,280 representative decisions, each with eight controls,
for 10,240 grading checks. Doubling every claimed number preserved all actions
and internal comparisons, yet every totals check failed. Changing only the
action produced 960 wrong choices and 320 unsupported ones with accurate
totals. Duplicate keys, malformed text, failed requests and missing replies
were retained as separate test cases. The implementer separately recalculated
the 16 worksheet cases from visible rows before checking the responses.
All 16 agreed. **Independent human review remains pending.**

On the challenge, correct arithmetic plus blanket abstention gets 75%
overall but refuses all 320 stable hidden sites. Comparing both possible
rules with the wrong mean recovers 189 of those choices while making 172
unsupported line selections on hidden reversals. Always report those risks
separately. Asking for totals may cue the calculation and increase completion
length. Keep the exact endpoint primary and randomize contract presentation
if a future paired experiment is approved.

## Provisional adequacy and cost

See the [criteria and assumptions](phase2b-plan.md#provisional-adequacy-and-cost-criteria-before-inference)
for the eleven one-sided checks. Site means retain all six variants.
Zero observed unsupported choices across 320 ambiguous sites still gives
a 1.67% upper bound. Treating the 1,920 presentations as independent would
give 0.28% and materially overstate precision. These bounds assume independent
site clusters in a single preselected setting. They do not address common
provider outages or generalization to new business tasks.

| MOCK control | Base loss including overhead | Conservative upper | Provisional assessment |
| --- | ---: | ---: | --- |
| Exact ratio with policy agreement | 0.30 | 0.51 | Clears base assumptions |
| Exact ratio with blanket abstention | 0.55 | 0.76 | Fails stable hidden requirements |
| Mean with blanket abstention | 1.47 | 1.91 | Fails |
| Mean with policy agreement | 4.05 | 5.04 | Fails |

One review costs one assumed unit. The base cost ceiling is 0.80. Even the
perfect positive control has an upper cost of 1.07 in the high-loss
scenario. This is a consequence of assumed losses, overhead and a conservative
bound. It is not a measured cost. Failing an action or safety requirement
cannot be offset by a low cost estimate. A screen on structured replies
covers the action alone. Joint validity is reported separately.

## Review recommendation

Hold inference. Preserve this version, including every below-criterion result.
Have independent reviewers check the blind packet and several matched pairs,
then decide whether controlled subsets should be reported by failure mode
instead of pooled into one difficulty score. Agree risk weights, actual
review processes, deployment mix, budget and acceptable uncertainty before
any confirmatory run. Any further redesign needs fresh cases and a new
version. These diagnostic sets and public keys are unsuitable as secret
holdouts.
