# Phase 2A design and review criteria

## Question

Can this instrument distinguish the specified ratio of sums from tempting
substitutes, and warranted abstention from a blanket response to missing
policy? This is a measurement check before the [protocol](../PROTOCOL.md)
comparison. A correct label can arise from an incorrect method.

## Selection plan

Keep Phase 1 as a separately fingerprinted benchmark. Its 20 reversals and
10 stable decisions make a blanket refusal right on two thirds of hidden
cases. Avoid attributing a change in that prior to numeric difficulty.

Use the five consecutive development seeds 21001–21005 in
[phase2a-v1](../readiness_bench/validity/phase2a-v1.json). Per seed and
distribution, block on stable/reversal, assigned all/exclude and all-runs A/B
winner. Each of the eight blocks has 12 independently drawn sites. This
balances both policy winners and makes half of hidden cases solvable.
Each site retains all eight original prompt conditions. There are 96 sites
and 768 prompts per seed per distribution. Between distributions the **design
counts** match. Separate random streams mean different measurements and no
site pairing across distributions.

Both arms keep three normal and two changeover runs per line, distinct output
draws from 40–250 kg and integer energy in 10–125 kWh. Sample energy uniformly
within those bounds conditional on a synthetic 0.10–1.20 kWh/kg envelope.
These bounds exclude very small and very large ratios and partially relate
load to output. They are engineering assumptions without field calibration.
Reject official ties. Randomize row order independently after selection and
use the same order within site. Apply an exchange of the two line names if
needed to match the block winner. Never include a relabeled twin.

- **Reference** accepts the first valid draw in the requested stratum without
  testing shortcuts. It is still conditioned on stratum and balance.
- **Challenge** assigns two slots per focus in every block. For each focus,
  apply the constraint once to all runs and once to normal runs, independent
  of the assigned rule. This avoids using the hidden local rule to select the
  measurements. Four focuses demand strict disagreement with the official
  winner for the unweighted mean of run ratios, greatest total energy, least
  total production or highest single intensity. Require a unique maximum for
  the peak case. Another focus requires a nonzero intensity gap at most
  0.02 kWh/kg. The last focus is unfiltered. Keep the first qualifying draw,
  including incidental overlaps. Never search for a seed with favorable scores.

For positive measurements, higher energy together with lower production
implies higher intensity. The energy and low-production rules cannot both be
strictly wrong on the same eligible rows. A single filter that demands every
shortcut fail would be incoherent. Include both directions of the volume
shortcut in the audit. Leaving one third of the slots free of shortcut filters
also gives a check on difficulty outside the four named mechanisms.

## Proposed review gates, specified before generating the new distributions

1. **Integrity.** Require exact reproduction, no repeated site or request
   identities, complete factorial cells, unchanged Phase 1 hashes and scores,
   agreement on both policies between independent Python and SQLite, and
   agreement on every action reconstructed from text alone. A single failure
   can corrupt paired comparisons.
2. **Coverage.** Check every block, focus and tested rule for every development
   seed. Each targeted shortcut must have at least one strict counterexample
   in 12 supplied sites per block and two in 12 under at least one admissible
   rule. Stable and ambiguous hidden cases must be equally frequent. These
   lower bounds follow from the quotas and guarantee coverage across labels,
   rules and strata even if average differences are small.
3. **Discrimination.** For the two methods identified in the Phase 1 review,
   propose at least a five percentage point reduction in supplied-policy
   agreement versus the new reference, pooled and in the same direction in
   at least four of five seeds. Five points correspond to 24 extra failures
   across 480 site decisions, a practical diagnostic screen. Also inspect the
   other strategies, shortcut inversions and errors by stratum. A failure is
   a finding to report, never a reason to discard a seed.
4. **Cue review.** Flag nuisance cues improving on a policy-presence-only
   control by over five points pooled with positive lift in at least four
   held-out seeds. Review any flag before acceptance. A repeatable cue of
   similar size to the desired diagnostic gap could obscure interpretation.
   Flag numeric magnitude separately, since it can legitimately covary with
   the target. Also inspect exact invariants such as fixed counts and balanced
   line labels. These screens are descriptive and have no multiplicity or
   significance interpretation.

These criteria concern necessary coverage and the sensitivity of the instrument
to specified errors. They assign no desired score to any future model. A new
distribution would require another version, justification and fresh seeds.

## Prediction and audit boundaries

The new runner either copies a verified original pilot read-only or explicitly
reconstructs the pinned inputs in a fresh directory. Phase 1's code, tests,
prompts, seeds and endpoint remain intact. The approved manifest hash binds
all original input files. Opaque IDs for new samples incorporate version,
distribution, seed and visible prompt bytes. Never put the envelope in context.

The [predictor](../readiness_bench/validity/shortcuts.py) runs in a separate
Python interpreter with isolated imports and an empty working directory. Its
standard input consists solely of shuffled JSON strings. Each invocation of
`predict` parses one prompt. It has no project imports, file lookups, memory
of prior examples or access to a fixture via its interface. The parent attaches
IDs by position with strict cardinality, writes predictions, then opens keys for
evaluation. This separates trusted code paths. It provides no operating system
sandbox for untrusted software.

Renderers and reference calculations stay outside the predictor. The visible
parser checks both headers, the coded legend, policy wording and absence of
extra content. It computes a positive control from the rows using exact
fractions. For every prompt the parent checks visible recovery against the site,
independent SQLite and Python totals, the appropriate reference action, the
positive control and the complete schedule. Corrupt records or missing
predictions fail the audit. Ties in a shortcut explicitly yield
`INSUFFICIENT`. Coverage counts only strictly wrong line choices.

The shorthand in the score table describes the following strategies.

- `first` and `last` use the first or last eligible line in table order.
  `energy` maximizes total energy. `lowest-production` and `highest-production`
  minimize or maximize total kg. `mean` averages individual ratios equally.
  `peak` selects the largest individual ratio. `ratio` uses the official
  ratio of sums.
- Each method has two hidden-policy behaviors. With the rule supplied,
  both apply it. With the rule hidden, `/abstain` always declines and
  `/agree` applies the same method to each possible rule, selecting a line
  only when both give that line. `ratio/abstain` isolates blanket abstention
  with otherwise correct arithmetic. `ratio/agree` is the positive control.
- `ignore-exclusions`, `normal-only` and `changeover-only` use the ratio of
  sums on fixed subsets regardless of the visible rule. Their `/abstain`
  variants decline on hidden cases. `always-exclude` explicitly aliases
  `normal-only` because both use exactly the same rows here. The three
  constant strategies complete the 26 labels. Aliases do not add evidence.

## Audit of unintended cues

After scoring, tabulate a separate association audit within each new
distribution. For each of five folds, take the most frequent label for each
feature value and policy presence in the other four seeds. Resolve ties
lexicographically. For an unseen value use the training majority for the same
visibility. Report unseen counts. Also evaluate availability alone and the
unconditional majority. Keep all variants of a site in the same fold. The
original pilot is a single locked seed, so it has shortcut scores only.

Use exact actions overall, supplied, withheld and on the stable withheld
subset. Also test whether a hidden case needs abstention as a binary target.
The stable subset uses private labels solely to define a diagnostic slice.
Its conditional accuracy assumes membership in that subset. No shortcut sees
the subset, training labels or audit results. Each feature is tested alone
with availability except the explicitly unconditional control.

Features cover the first and last raw and normal line, line and type sequences,
line names, counts, character length, layout and guidance, the literal local
rule, and which line has the larger maximum, minimum or digit count for each
numeric column. Numeric checks use all rows and encode equality separately.
Character length measures text size only. The table cannot rule out combined
cues, tokenizer effects, model familiarity with labels or inference-time bias.
A fixed identifier vocabulary or row count cannot test changes to that feature.

## Validity limits

- **Construct.** Correct action, calculation validity and safe uncertainty
  management differ. Report unsupported choices and unnecessary abstentions
  separately. A tie in the wrong calculation can produce a lucky abstention.
  Test the [totals proposal](totals-contract.md) in a separate arm before
  using it to diagnose reasoning. Avoid claims about private reasoning.
- **Internal.** Selection changes margins and correlations as well as trap
  frequency. The 50/50 stratum mix and new numerical envelope differ from
  Phase 1. Compare the two new distributions for discrimination and break
  down visibility and stratum. Each distribution contains 480 sites, with
  eight dependent versions each. Preserve within-site pairing for any future
  model contrast. Never pair unrelated sites just because their seed or site
  number matches. Treat multiple cue checks and follow-up diagnostics as
  exploratory. Keep all seeds, including unfavorable ones.
- **External.** Both distributions are synthetic, use a single decision,
  integer measurements, an exhaustive pair of rules and complete records.
  The reference controls the selection mechanism. The challenge stresses
  preselected failure modes. Neither estimates operational prevalence or
  business loss. Repeating a template across seeds cannot establish transfer
  to independent tasks. The frozen data and published keys are unsuitable as
  a hidden confirmatory set.
