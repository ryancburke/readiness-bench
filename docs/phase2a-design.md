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
