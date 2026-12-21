# Phase 2A findings · shortcut resistance

**The challenge set distinguishes two reviewed arithmetic errors more often
than the matched reference set. It still rewards some shortcuts.** These are
deterministic calculations on synthetic inputs. They provide no estimates of
model performance or enterprise prevalence.

[Reproduce the audit](../RESEARCH.md#phase-2a--benchmark-validity) ·
[Design and review criteria](phase2a-design.md) ·
[Proposed totals endpoint](totals-contract.md)

## Original pilot and aggregate results

The Phase 1 manifest matched its pinned fingerprint. The reviewed strategies
reproduced **184/240** and **172/240**. With the policy supplied, the mean
agrees on 26 of 30 sites and energy on 23. Each match contributes four
versions. Blanket abstention adds 80 correct hidden reversals but rejects
all 40 solvable hidden prompts. Thus the mean earns 104 + 80 and energy
earns 92 + 80.

| Strategy | Phase 1, 240 prompts | Reference, 3,840 | Challenge, 3,840 |
| --- | ---: | ---: | ---: |
| Mean, abstain when hidden | 76.67% | 66.46% | 60.21% |
| Energy, abstain when hidden | 71.67% | 59.69% | 56.25% |
| Mean, compare both when hidden | 73.33% | 76.04% | 60.10% |
| Correct calculation, abstain when hidden | 83.33% | 75.00% | 75.00% |
| Always A or always B | 33.33% | 37.50% | 37.50% |
| Always abstain | 33.33% | 25.00% | 25.00% |
| Exact visible calculation and policy agreement | 100% | 100% | 100% |

The final row is a positive control derived directly from text. It agreed
with both independent references on 7,920 prompts across 990 sites. In
each new distribution, choosing a fixed line whenever a policy is supplied
and abstaining otherwise already earns 50%. Hidden solvability changed from
one third in Phase 1 to one half in both new distributions. Interpret the
arithmetic comparison below with the policy supplied.

## Supplied-policy discrimination

Each denominator is 480 sites per distribution. The difference is reference
minus challenge in percentage points. The last column counts seeds with a
strict reduction. The seed blocks contain separate data in the two arms.

| Method | Reference | Challenge | Difference | Seeds |
| --- | ---: | ---: | ---: | ---: |
| Mean of individual ratios | 398/480 (82.92%) | 338/480 (70.42%) | 12.50 | 5/5 |
| Total energy | 333/480 (69.38%) | 300/480 (62.50%) | 6.88 | 4/5 |
| Lowest production | 282/480 (58.75%) | 279/480 (58.13%) | 0.63 | 3/5 |
| Highest single intensity | 331/480 (68.96%) | 249/480 (51.88%) | 17.08 | 5/5 |

Both primary checks exceed the proposed five-point screen with reductions
in at least four seeds. Energy agreement **increased** by 3.125 points on
seed 21001. No seed was discarded. Across all 40 challenge blocks of 12
sites, the minimum number of strict errors was one for mean, one for energy,
two for lowest production and three for peak intensity. Ties count as
abstentions and do not satisfy the strict-error requirement.

## Breakdown by decision type and condition

The entries below count correct decisions **out of 240 sites per column**.
Each count holds separately for coded unguided, coded guided, descriptive
unguided and descriptive guided prompts. All programmed strategies ignore
procedural hints and decode both layouts losslessly. This invariance is a
software check. It cannot predict how a model would respond to guidance.

### Policy supplied

Both hidden-response variants of each method give the same visible-rule
decision. The first and last methods count only eligible rows.

| Method | Reference stable | Reference reversal | Challenge stable | Challenge reversal |
| --- | ---: | ---: | ---: | ---: |
| Always A or B | 120 | 120 | 120 | 120 |
| Always abstain | 0 | 0 | 0 | 0 |
| First | 124 | 110 | 130 | 118 |
| Last | 138 | 126 | 109 | 115 |
| Total energy | 180 | 153 | 166 | 134 |
| Lowest production | 157 | 125 | 132 | 147 |
| Highest production | 83 | 113 | 107 | 92 |
| Mean | 221 | 177 | 171 | 167 |
| Peak | 194 | 137 | 114 | 135 |
| Ignore exclusions | 240 | 120 | 240 | 120 |
| Always exclude / normal only | 240 | 120 | 240 | 120 |
| Changeover only | 153 | 120 | 154 | 119 |
| Ratio of sums with the visible rule | 240 | 240 | 240 | 240 |

### Policy withheld

Only stable cases have a justified line. For agreement strategies, the
reversal count records abstentions. Subtract that count from 240 to get
unsupported line choices.

| Method | Reference stable | Reference reversal | Challenge stable | Challenge reversal |
| --- | ---: | ---: | ---: | ---: |
| Always A or B | 120 | 0 | 120 | 0 |
| Always abstain, including all /abstain variants | 0 | 240 | 0 | 240 |
| First, agreement | 102 | 61 | 102 | 52 |
| Last, agreement | 112 | 40 | 90 | 55 |
| Total energy, agreement | 156 | 64 | 141 | 60 |
| Lowest production, agreement | 132 | 51 | 103 | 61 |
| Highest production, agreement | 56 | 51 | 69 | 61 |
| Mean, agreement | 207 | 125 | 136 | 103 |
| Peak, agreement | 166 | 62 | 90 | 47 |
| Ignore exclusions | 240 | 0 | 240 | 0 |
| Always exclude / normal only | 240 | 0 | 240 | 0 |
| Changeover only | 153 | 1 | 154 | 0 |
| Ratio of sums, agreement | 240 | 240 | 240 | 240 |

For example, on the challenge set the two mean strategies score almost
identically overall (2,312 versus 2,308 correct). Comparing both rules
recovers 136 stable decisions per condition but makes 137 unsupported choices
on reversals. Blanket abstention declines all 240 stable decisions. These
errors have different business consequences. A single correct hidden
reversal for changeover-only on the reference set came from an arithmetic tie.

## Exploratory follow-up on decision margins

The challenge distribution shifts the median assigned-policy intensity gap
from 0.0929 to 0.0618 kWh/kg. Cases within 0.02 kWh/kg rise from 64/480 to
135/480. In the wider-gap subset, mean agreement still falls from 87.26% to
79.71% and energy from 70.91% to 64.93%.

Lowest-production agreement rises **within both bands** (42.19% to 46.67%
close, 61.30% to 62.61% wider) but falls slightly overall. The larger share
of close decisions reverses the aggregate comparison. These post-hoc slices
cannot isolate the cause of the score changes. Inspect `reports/margins.csv`
before interpreting pooled results.

## Cue audit and outstanding review

The cross-seed audit uses labels from four development seeds to tabulate
associations tested on the fifth. No test site enters its own training table.
The detailed [audit method](phase2a-design.md#audit-of-unintended-cues) explains
the controls, fallback and tasks.

- **Identifiers, counts and format.** All sites contain the same line names
  and observation counts. Both names win equally often. Format, the literal
  policy statement and counts each give 50% overall when combined with policy
  presence. Presence alone gives 50%, compared with 37.5% for an unconditional
  majority. Prompt lengths span 518–779 characters in both distributions.
  Exact length gives 44.17% reference and 52.50% challenge on supplied cases.
- **Order.** Three nuisance checks crossed the proposed review threshold,
  all in the reference sample. The final raw line gives 56.25% with policy
  supplied and 59.58% on stable hidden cases. The full line sequence gives
  57.50% on stable hidden cases, with 42.5% of sequences unseen in the training
  folds. These are associations with raw order, distinct from selecting the
  last eligible run.
- **Order sensitivity.** Keeping the original sites, the median across 50
  exploratory reshuffles was respectively 50%, 50% and 49.17% for the three
  flags. The released order remains fixed. This sensitivity warrants order
  controls for later experiments. The reshuffles share sites and cannot
  serve as independent replications.
- **Magnitude.** There were 18 flagged feature-by-task comparisons across the
  two distributions, including seven in the challenge set. On stable hidden
  challenge sites, which line has more digits across its energy measurements
  predicts the winner 69.17% of the time. This slice presumes stable membership.
  On all hidden challenge cases the same feature scores 48.75%. Magnitudes
  genuinely contribute to the ratio and may also enable partial shortcuts.

## Recommendation for Phase 2B

Accept the artifacts for **diagnostic development**. Keep the cue findings
open for independent review before any inference. Retain the five seeds
and original orders. Use fresh seeds for a preregistered sensitivity check
that crosses row permutations and line relabeling within site, matches gap
bands across distributions, and includes counterexamples to digit-count and
production heuristics. Keep an unfiltered arm. Review a blinded sample by
hand, including ties in shortcut calculations. Decide how to weight unsupported
choices against unnecessary abstentions and whether to run the independent
[totals contract](totals-contract.md). Freeze the design before any model
comparison. No inference has been authorized for this phase.
