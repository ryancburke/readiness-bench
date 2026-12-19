# Phase 2C findings · synthetic checks and mock outcomes

**Recommendation for independent review.** Consider the 96 supplied-policy
cases for local feasibility only. Treat the hidden-policy and opaque cases
as diagnostic exercises. A person who knows the sampling rules can deduce
the private policy on every site. This development set cannot serve as a
blind confirmatory benchmark. No model was run and no inference costs,
throughput or capability differences were measured.

[Sampling plan](phase2c-plan.md) · [Evidence specification](phase2c-readiness.md) ·
[Analysis plan](statistical-analysis-plan.md) · [Reproduction and review](phase2c-operations.md)

## Historical checks

Phase 1 and 2A were rebuilt in isolation before reproducing Phase 2B.
The verified Phase 2B merge is `d9919852b28aff4bf1d2a30dd1ac9aacff3c8a6a`.
The remote annotated tag `v0.2.0` has object ID
`cd6e2174440c980ec68c14ab8220b2cdcbc3d608` and dereferences to that merge.

| Frozen input | Manifest SHA-256 |
|---|---|
| Phase 1 | `5537e860fa57167bb5e573e06ef5ab7e0f0121b92d316c36b44fafc6656f8b83` |
| Phase 2A | `759de56489539ca05ad420898bbce6b53e9eb59dd2180f04f4f4c62b1a077ba5` |
| Phase 2B | `bbcfaebd1fa000544bd4206a610b9c6208efca8300f5caadee48ec452107c02e` |
| Phase 2C development | `ca2ee8dcd6d894abeda9eaab995168fea33b6f6aca1f710ba55221b3639ed963` |

The 72 pre-existing tests passed at baseline. The 1,920 Phase 2B sites,
640 matched pairs, 184,320 unique prompts and 43 hashed artifacts reproduced
exactly. All four original reductions remain unchanged. Only the unweighted
mean passed the proposed check. The matched-only versus challenge-only
success counts were 131/78 for mean, 146/141 for energy, 161/135 for
production and 142/127 for digits. Those are paired differences between
programmed strategies on synthetic cases. The [full Phase 2B report](phase2b-results.md)
remains the historical record.

All 95 tests, including the 72 historical tests, passed locally with
Python 3.12.12 and 3.15.3. The regenerated Phase 2C directories were
byte-identical. The six-scenario JSON report and the 18-case blinded
worksheet also matched across interpreters. Their SHA-256 digests were
`d04b5c4f79e2c70a977a2124f4a4277e06c1b144776b36634e842da6ab3696ba`
and `ca03a0b8eca8e5b7714ca65505874322f49188002b621c6757c4a9709b62486d`
respectively. Run manifests separately record machine and interpreter
provenance and can therefore differ across machines.

## New checks on field and status meanings

On the historical data, the larger sum and larger maximum identified the
production column in 1,920 of 1,920 sites. Larger minimum identified it in
1,909, with one tie. The normal symbol was always the more frequent code.
Among the 960 assigned exclusions, exchanging the status meanings preserved
288 decisions and reversed 672. These are retrospective diagnostics.
Historical questions with the key still supply their intended evidence.

The new design changes both the numerical distribution and row counts.
Each site has eight runs instead of ten. Both columns use the same digit
width and draw pool. The 24 sites cross both assigned policies and both
strata, with six sites in each combination. Every such group has three A
and three B supplied winners. Eight sites each use two, three or four digits,
eight fall in each relative margin band and eight target each shortcut.
There is one draw per slot after rejection. Neither the distribution nor
the difficulty is directly comparable to earlier phases.

- The larger sum now identifies kg on 10/24 sites, maximum on 12/24,
  range on 13/24. Uniqueness and status frequency tie throughout. The
  first run is normal 12 times and the last 15. Normal runs have greater
  aggregate intensity 13 times. Observed column covariance is positive
  at 16 sites. These checks do not exclude learned combinations.
- The unweighted mean selects the correct supplied line 10/24 times,
  total energy 11/24 and lower production 14/24. First and last line
  select correctly 13 and 12 times. These distributions deliberately
  contain targeted failures.
- **Post-hoc review checks.** Choosing A when kg is first and B otherwise
  scores 16/24 supplied. Abstaining when Q denotes normal and applying
  that rule otherwise scores 14/24 hidden versus 12/24 for blanket
  abstention. Subtracting kg from kWh, which is dimensionally invalid,
  selects the correct line 17/24 supplied. The energy and output totals
  rank the lines in the same order 23/24 times. These examples were
  identified after sampling. They are reported separately by the CLI.

## What is actually identifiable?

Every prompt has a visible-only interpretation check and a separate
source calculation. All 552 prompts and 1,008 interpretations agreed.
All 4,416 source projections covering the eight combinations of mapping
and policy exchanges per prompt gave the expected result. The 1,008
hidden-equivalent projections were byte-identical and the other 3,408
changed. The identity transformation is included.

| Decision condition, per 24 sites | A | B | INSUFFICIENT |
|---|---:|---:|---:|
| R0, both mappings and policy absent | 0 | 0 | 24 |
| R1, measurement meanings supplied | 5 | 4 | 15 |
| R2, coded full key and hidden policy | 6 | 6 | 12 |
| R4 or R5, local policy supplied | 12 | 12 | 0 |
| Equally authoritative conflicting rules | 6 | 6 | 12 |
| Numeric key removed, policy supplied | 0 | 0 | 24 |
| Status key removed, policy supplied | 9 | 9 | 6 |

With status absent, the twelve all-runs decisions ignore the code. Six of
twelve exclusion decisions survive both mappings, six require abstention.
Each direct mapping probe has twelve of each factual answer when keyed and
24 unresolved answers when withheld. The probe template allows simple
copying or matching “unknown order”. R0 also rewards blanket abstention
perfectly. Do not equate any single such score with semantic understanding.
The Wh conversion preserves the winner even when the scaling is ignored.
Coded prompts are 20 characters longer than descriptive ones. Steps add
165 characters. The largest prompt is 755 ASCII bytes. Actual token lengths
including system and chat wrappers remain unknown.

## Adversarial access to the sampling rules

A separate audit starts with the visible interpretations and gives a
hypothetical analyst the private gap and shortcut acceptance tests. It uses
no seed, slot ID, assigned truth or answer key. For each candidate mapping
and rule, recompute digit tier, stability, gap band and strict shortcut
failure. Retain the candidate if it satisfies the chosen selection test.
Count sites where only one value of the target remains.

| Target | Prompt alone | Plus band | Plus shortcut | Plus both |
|---|---:|---:|---:|---:|
| Hidden policy with full key | 0 | 18 | 20 | **24** |
| Output field with numeric key absent | 0 | 0 | 21 | **21** |
| Normal code with status key absent | 0 | 17 | 17 | **21** |
| R0 winner | 0 | 0 | 10 | **18** |
| R1 winner | 9 | 17 | 21 | **24** |

These counts refer to private-world identification, not justified-action
success. Recovering a private policy on a reversal still cannot justify a
line under the visible contract. Selection can induce strong evidence-like
correlations even after balancing marginal frequencies. We preserved the
first draw, the failed diagnostic and the prompt-defined scores. No model
receives the acceptance rules. Access to the full repository, prior exposure
or learning across cases would break the intended experiment.

Before confirmation use a fresh generator with symmetric support. One
candidate is to select groups of underlying records using only criteria
invariant under all withheld mapping and policy exchanges. Then randomise
the hidden assignments independently. Keep each such group in one split.
Use separate stress sets for failures that cannot be targeted symmetrically.
Repeat the private-support check, superficial cue tests and blinded review
on the new templates. Never optimise these 24 cases until the flags disappear.

## Simulated verification

The following values come from six deliberately injected outcome patterns.
They validate the analysis code. They carry no evidence about actual model
performance. All gains, contrasts and descriptive site-resampling intervals
are in percentage points.

| Injected pattern | First gain | Second gain | First minus second | 95% resampling interval | Second off minus first on |
|---|---:|---:|---:|---:|---:|
| Second benefits less | 33.33 | 8.33 | 25.00 | 8.33 to 41.67 | −16.67 |
| Second benefits more | 8.33 | 29.17 | −20.83 | −41.67 to 4.17 | 8.33 |
| Equal gains | 16.67 | 16.67 | 0 | −20.83 to 25.00 | 0 |
| Guidance harms both | −16.67 | −8.33 | −8.33 | −25.00 to 12.50 | 41.67 |
| Ceiling clips larger latent change | 16.67 | 4.17 | 12.50 | 0 to 25.00 | −4.17 |
| Accuracy improves with greater risk | 8.33 | 8.33 | 0 | −16.67 to 16.67 | 29.17 |

In the last example overall accuracy across the 192 factorial calls rises
from 77.08% to 89.58%, with unsupported choices rising from 0/48 to 12/48
ambiguous calls (three of twelve sites). The two equal guidance gains hide
that change. Holding overhead equal, the assumed loss difference is
(unsupported loss − 1 − 3 × wrong-choice loss) / 16 review units per
decision. The Phase 2B base assumptions give −0.375 and the high-loss
assumptions give +2.4375. These are illustrative pooled point costs.
No operational prices, deployment mix, loss calibration or economic benefit
were observed. Risk requirements remain separate.

## Review and recovery

Separate offline review passes checked visible evidence, statistical and
economic interpretation, and software recovery. These were automated
technical reviews. Independent human judgement remains outstanding.

- The evidence review reproduced all actions and totals, identified the
  sampling leak and caught a grain discrepancy and an overly permissive
  probe parser. Both layouts now state the grain. Exact probe questions
  and injected text rejection are tested.
- The execution review found replacement writes and design drift. The
  ledger now rejects replacement as well as duplicate insert, update
  and delete operations, and compares the design on resume. A forced
  process exit during call three charged three attempts. Resume stopped
  at eight with seven completions and one interrupted slot. A second
  resume was inert. A separate staged CLI run progressed through
  96, 192 and 240 attempts, matching the replay digest.
- The statistical review independently recomputed paired effects with
  one, three and seven trials, and exposed misleading zero unsupported
  rates during total unavailability. Reports include both availability
  and the adverse composite. Paired layout differences and relative
  gains computed before rounding are included.
- The deterministic mixed mock left 26 failed and 21 invalid replies
  among 96 scheduled calls. All remain in the denominator. The full
  mixed run accounted separately for 456 decisions and two sets of
  48 mapping probes. Mock failures are deliberately manufactured.

There is no inference adapter in this version. Human review, a separately
approved model configuration, a hardware preflight and a new authorisation
are required before any local experiment.
