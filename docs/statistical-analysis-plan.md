# Phase 2C statistical analysis plan · exploratory v1

The [protocol](../PROTOCOL.md) fixes the primary contrast. The site selection
and pilot triggers were [recorded before generation](phase2c-plan.md) in
`984f975`. This detailed plan follows inspection of synthetic fixtures and
mock checks. It is an internal design record, with no external registration,
real responses or confirmatory status.

## Population and targets

The unit is one synthetic manufacturing site. There are 24 selected sites
from a single template. Equal site weights define the pilot mixture.
Report stable and reversal results separately. The experimental unit
for a prompt intervention is the matched site under both conditions.
Layouts, six possible presentations in earlier studies, alternative
mappings, policy cases, contracts, models and repeat calls do not multiply
the independent sample size. Keep variants and any explicit matches in one
cluster in future sampling, splitting, cross-validation and resampling.

Let Y be exact correct action on a scheduled call. In the supplied-policy
factorial, average repeats within configuration, site, layout and guidance.
Let G(m,i) be the mean across both layouts of that site's guided success
minus goal-only success. The primary interaction, in percentage points, is

    D = 100 × mean_i [ G(first,i) − G(second,i) ]

The first and second configurations correspond to the prespecified
lightweight and comparison configurations. Positive D means a larger
guidance gain for the first. Reverse the order and the sign reverses.
Report both baselines, absolute gains, headroom, relative gain (gain
divided by baseline, undefined at zero), and the four correct/incorrect
transitions. Transition counts use paired calls. Effect estimates use
sites. The comparison is conditional on the two frozen configurations,
the compute regime and these cases. No capability ranking is fitted here.

Secondary outcomes include the paired descriptive-minus-coded accuracy
difference averaged over guidance and repetitions, hidden stable and
hidden reversal scores, wrong lines, unsupported choices on ambiguous
cases, correct abstention, unnecessary abstention, unavailable responses,
repeat consistency and physical line changes after undoing permutations.
Show the number of comparable valid pairs and all scheduled pairs.
Report field and status probes separately. Never pool them into the
decision score. Cumulative bundles receive per-condition outcomes only.
An action change on revealing a policy can be correct in both conditions.
Do not interpret the raw ladder slope as the value of cleaning.

## Substitution and adequate performance

Compare the second unguided configuration to the first guided one,
within the same site, layout and repeat. On supplied cases estimate
second minus first success in points. On ambiguous hidden reversals
estimate second minus first unsupported choices. Higher is better for
the first quantity, lower for the second. Report both arm risks and
unavailable rates, their differences and the difference in the composite
unsupported-or-unavailable rate. No valid replies in an arm makes a safety
assessment impossible. Even low positive availability is insufficient to
claim safety. All-scheduled unsupported incidence counts only actual
unsupported choices. Timeouts cannot establish safer behaviour.

For a **future** confirmatory non-inferiority test, choose a decision owner,
target population, comparator, risk limits and tolerable accuracy deficit
δA and excess risk δU before outcomes. Require the lower bound on the
accuracy difference to exceed −δA and the upper bound on the unsupported
difference to be below δU. Require separate absolute accuracy, risk and
coverage screens for both configurations, including stable hidden cases.
Choose the family of claims and simultaneous one-sided bounds before
running. Two-sided equivalence would require both bounds to fall within
the approved interval. Failure to detect a difference cannot establish
either claim. Repeat this contrast separately for lossless preparation
changes. A missing fact that changes the justified target needs a different
estimand.

For minimum sufficient readiness, freeze a partial order or concrete
investment path and all candidate cells. Report all passing, failing and
inconclusive cells with simultaneous uncertainty before identifying minimal
ones. A lower unresolved cell can preclude a claim of minimality. Avoid a
monotonicity assumption and distinguish the cheapest feasible cell from
the one with the fewest interventions. Aggregate gains alone cannot settle
adequacy. No non-inferiority margins or deployment claims are approved.

## Incompleteness and exposure

- Preserve every scheduled ID and trial. Unscheduled IDs and duplicates
  stop ingestion. A label must match the specified contract after trimming
  outer ASCII space, tab, CR and LF. Other text, non-strings and malformed
  replies are invalid. An explicit INSUFFICIENT is a decision.
- For the primary estimate score failures, interrupted reservations, missing
  replies and invalid outputs as unsuccessful. Keep their counts and
  individual call IDs. Interrupted calls are failed in analysis and
  identifiable separately in the ledger. An unattempted call remains missing.
  A partial run has administrative missingness. Its full-panel estimate
  describes completion as well as success. Examine its planned stage before
  continuing. Never draw performance conclusions from partial schedules.
- Show a paired completed sensitivity excluding failures and missing replies
  and a paired valid-only sensitivity also excluding invalid replies.
  Require all configurations and both guidance states within a site,
  layout and trial. Average retained trials within layout then available
  layouts within site. Give retained pair and site counts, leaving estimates
  absent if no pairs remain. Selective completion can bias both sensitivities.
- Keep fresh contexts and identical scheduled prompts across configurations.
  Stage order deliberately separates supplied from hidden calls. This can
  confound phase with drift or time. For a future comparison use a frozen
  randomised, interleaved schedule with blocked execution order and no
  cross-call memory. Report truncation, differential refusals and incidents.

## Uncertainty and precision

Use 2,000 deterministic bootstrap samples with seed 23002. Sample whole
sites with replacement within stable and reversal groups, retaining group
counts and all paired observations. Use ordered draws 50 and 1,950
(one-based) as descriptive 95% percentile limits for complete-schedule
effects. Sensitivity estimates are point estimates. This resampling
conditions on the observed mixture and does not recreate all fixed
digit, target and gap quotas or template dependence. A constant bootstrap
distribution is flagged. It conveys no assurance about rare failures.
Shared infrastructure outages, provider randomness and a single program
template limit interpretation. These intervals are exploratory.

The 24-site pilot has no claimed power. A rough two-sided 5% planning
approximation for 80% power is 2.80 times the standard deviation of
site-level differences divided by the square root of the number of sites.
At a hypothetical SD of 0.50 this is about 28.6 points at 24 sites.
A five-point effect would suggest about 784 independent sites before
allowing for clustering, attrition, discreteness or multiple comparisons.
Estimate the variance on independent development data and simulate the
actual paired design over a range of correlations, headroom and failure
rates before freezing confirmation. Increasing repeats reduces call noise
without adding sites.

Keep all eleven [Phase 2B criteria](phase2b-plan.md) and their proposed
bounded-mean intervals separate. With zero unsupported choices, the
illustrative one-sided upper bound is 1 − (0.05/11)^(1/n) for n independent
ambiguous sites. At n = 12 it is 36.20%. Even a zero-event result requires
at least 267 independent ambiguous sites to clear 2% under that convention.
At 320 sites the bound is 1.67%. Two unsupported calls among 1,920
presentations of those sites can already leave the screen inconclusive.
Those conventions assume a preselected setting and population. Do not
transfer the screen mechanically to these selected 24 sites.

## Decisions before a larger comparison

One local feasibility configuration first. Apply the [review triggers](phase2c-plan.md)
and inspect both easy and hard strata. A gain of zero at a ceiling differs
from zero at a floor. A failed trigger requires diagnosis and independent
review before expansion. Keep failed versions. The injected ceiling example
clips designed success counts at 24 to test the reporting logic. It cannot
identify a latent effect from observed model outputs.

Freeze a single primary pair and interaction, minimum meaningful effect,
direction, interval method, sample size, model revisions, prompts and
response contracts. Report all outcomes. Secondary comparisons in this
pilot are exploratory with no multiplicity-adjusted discoveries. Prespecify
a hierarchy or simultaneous family correction for additional future claims.
Avoid optional stopping for a favourable result. Any sequential efficacy
design requires its own prespecified error control. Use withheld templates,
fresh generator families, independently verified keys, blinded review,
separate code and analysis freezes and no tuning on held-out responses.
Keep public anchors separate from uncontaminated tests.

A later multi-domain analysis could model within-site repeated binary
outcomes with site and template effects and guidance slopes by family or
domain. Fit only with enough independent higher-level units and check
calibration, separation and prior sensitivity. Report marginal probability
contrasts alongside any conditional model estimates. A mixed model cannot
create replication at a level sampled only once.
