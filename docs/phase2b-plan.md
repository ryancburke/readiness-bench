# Phase 2B measurement validation plan

This repository commitment precedes the first Phase 2B draws. It is an
internal design freeze for synthetic development, without a public registry
or human sign-off. The [primary research protocol](../PROTOCOL.md) stands.
No inference, new domain, paid operation or new business fact is involved.

## Sampling and contrasts

Pin both earlier manifests. Leave all earlier programs, seeds, cases and
tests intact. Use the [new configuration](../readiness_bench/validation/phase2b-v1.json)
and independent streams for five fresh seeds 22001–22005. Use Phase 2A's
integer envelope, two possible policies, no official ties, fixed row counts
and both independent reference engines. Per seed, cross the following.

- Stable/reversal, assigned all/exclude and all-runs winner A/B.
- Eight focuses and a tested rule of all/exclude, crossed with assignment.
  Each of the 8 blocks therefore has 16 cases. Balance labels by exchanging
  line names as needed. Randomize final order independently of acceptance.

Sample three arms, each with 640 distinct sites. No seed shopping or
relaxing criteria if a stream reaches the limit. Report failure.

1. **Unfiltered** accepts by stratum alone, with the same label and policy
   balance. Keep the full range of margins and never filter on cue performance.
2. **Challenge** requires a strictly wrong line for the tested focus. Four
   cues compare all raw rows as in the prior audit. Choose more digits across
   energy entries, fewer digits across production entries, highest single
   energy, or lowest single production. Four use the tested eligible subset.
   Choose least production, most energy, highest unweighted mean of run
   intensities, or highest single intensity. Ties do not qualify. Filters
   depend on the tested rule, independently crossed with the local policy.
3. **Matched** is a separately sampled comparison. Take the first unused
   draw in the same stratum and same two margin bins as each challenge case,
   without inspecting its shortcuts. Match assigned policy and winner
   orientation too. No shared measurements. Pair IDs are private design data.
   Queue requests for the same cell in seeded order. Do not select among
   matches by score.

For each policy, the gap is the absolute difference in official kWh/kg.
Index by ceiling of 100 times the exact gap. Restrict both matched arms
to bins 1–20 and reversals to a sum of bin indices at most 22 for common
support. This avoids sparsely supported opposite extremes. Each pair must
differ by strictly less than 0.01 kWh/kg under **both** policies, including
the rule absent from the prompt. Verify joint counts within every seed and
block, and report actual discrepancies. This matches binned gaps. Residual
within-bin variation and changes in other features can remain. Report the
unfiltered distribution separately. None estimates actual prevalence.

## Within-site controls

For each site render a random baseline order, its reversal and a distinct
seeded shuffle, each with original labels and A/B exchanged. Cross every
transformation with all eight Phase 1 conditions. Present exact action and
totals-v1 in separate, paired schedules. Require distinct IDs and unchanged
evidence. Each endpoint has 92,160 requests from 1,920 site clusters. Never
treat transformations, endpoints or repeated prompts as independent sites.

Reuse the 26 deterministic labels and test raw magnitude and row-position
rules. For new numeric cues, ties abstain, and missing policy always triggers
abstention. Analyze numeric shortcuts primarily with the policy supplied,
one vote per site. Report correct, strictly wrong and abstention separately.
Audit unsupported versus unnecessary abstentions on the original endpoints.
Compare each transformation to the corresponding baseline, mapping swapped
responses back to physical lines. Report within-site disagreement even if
pooled accuracy is unchanged. Check the original raw order and magnitude
associations on held-out seeds. Keep all variants of a site and both members
of each match together. Use training counts only for post-scoring cue audits.

## Proposed instrument criteria

- Require exact reference agreement and visible recovery, no repeated site
  measurements or identities, balanced cells, complete pairings, exact
  joint bin counts, strict counterexamples in every focus block and zero
  order or label errors for the exact calculation. Invalid, dropped and
  corrupt fixture records fail verification.
- Carry forward the Phase 2A screen for mean and energy and apply it to
  energy digits and lowest production. Require at least 5 percentage points
  lower supplied accuracy in challenge versus matched, positive in at least
  four seeds. Report each separately, including failures. Inspect selection
  effects, ties and inverse shortcuts. At least one strictly wrong line per
  target per supplied 16-site challenge block is necessary for coverage.
- As in Phase 2A flag nuisance associations with over five points of lift
  versus policy availability and positive lift in four or more seeds.
  Separate magnitude flags. Treat these as review prompts, without a
  significance claim. Do not optimize the seed or a future model's score.
- Independently recover the required integer totals from visible text.
  Compare against both reference implementations. Exercise the frozen
  structured grader on correct, corrupted, internally inconsistent, tied,
  unsupported and malformed examples. Include missing and failed records.
  Produce a shuffled answer-free sample for manual reconstruction covering
  all arms and solvability classes and including shortcut ties. Keep the
  answer sheet separate. Automated checks cannot replace independent review.

## Provisional adequacy and cost criteria before inference

These are proposed research thresholds for independent review. They are
assumptions, with no operational or pricing evidence. Preselect one model
configuration, endpoint, layout, guidance setting and target population
before confirmation. Use unguided descriptive exact action in the unfiltered
arm as the default decision screen. Report the other cells as sensitivity
analyses. The protocol's paired guidance interaction is a different estimand.
Passing one configuration never establishes equivalence or permits searching
many cells and reporting a winner.

Use the complete schedule. For each site average each binary indicator over
the six presentations. Then average equally over relevant sites. Score the
following eleven directional bounds together.

| Population | Required limits |
| --- | --- |
| Policy supplied, separately stable hidden | Success at least 90%, wrong line at most 5%, unnecessary abstention at most 5%, unavailable at most 2% in each |
| Ambiguous hidden | Correct abstention at least 95%, unsupported choice at most 2%, unavailable at most 2% |

Unavailable covers invalid, missing and failed requests with separate counts.
Require the lower success or abstention bound and upper risk bounds to clear
the corresponding thresholds. The tighter limit for unsupported choices
reflects the higher assumed harm. Separate coverage requirements prevent
gaming the risk limits by refusing every decision.

Use one-sided bounded-mean Chernoff limits, solving
`n * KL(observed || boundary) = log(11 / 0.05)` for the relevant endpoint of
the binary relative entropy interval. Use site counts, including sites with
no replies. For independent observations in [0,1] the Bernoulli exponential
moment bounds each site's moment by convexity. Concavity of the log moment
in the site's mean gives the bound at the average mean. A union bound over
11 checks provides at least 95% simultaneous coverage for the single frozen
screen under independent site sampling. This is conservative, handles zero
errors and allows different site means. Shared templates, correlated outages
and selection across configurations require a new uncertainty plan. No
confidence statement about models follows from these deterministic checks.

Normalize review of one decision to one loss unit. Both kinds of abstention
incur review. A correct line costs zero loss, wrong line 10, unsupported
choice 25 and unavailable response 2. Add 0.05 assumed overhead per
scheduled decision for preparation, maintenance and inference. Weight supplied,
stable hidden and ambiguous hidden by 1/2, 1/4 and 1/4. Require the conservative
cost upper bound to be at most 0.80, a proposed 20% saving versus reviewing
everything. For ambiguous cases start at one and add excess costs above review.
Use the same simultaneous upper bounds for each adverse outcome. Show low
and high scenarios separately and the affordable overhead. Future decisions
need measured overhead, deployment weights and independently agreed losses.
If a point estimate violates a limit, report failure. If points clear but a
bound does not, report inconclusive. Clearing all bounds is conditional on
these synthetic assumptions. It is never authorization for inference.
