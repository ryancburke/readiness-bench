# Design review before Phase 1

## What this experiment can answer

**Research question.** Do increasingly capable foundation models need less data
preparation, semantic enrichment and explicit analytical guidance for equivalent
business decisions? Keep that question open. A stronger model might benefit more
from structure, and two configurations can have the same gain at very different
levels of accuracy.

[Protocol v0.1](../PROTOCOL.md) gives a narrower first test. With the local
rule supplied, does guidance improve exact action success more for a prespecified
lightweight configuration than for a flagship configuration? Crossing layout,
policy and guidance within the same site makes this contrast interpretable.
The offline pilot can test the instrument, including its answer keys and scoring.
It cannot establish any model effect. Even a successful two-model experiment
would estimate a configuration-by-guidance interaction on one task. It would
leave the general capability gradient and the cost of achieving parity open.

## Separate the interventions

| Potential confusion | Control and interpretation |
| --- | --- |
| Availability versus accessibility | Coded CSV with a complete key and descriptive columns encode the same rows, units and code meanings. Reconstruct the rows from each prompt. Removing the local rule changes available knowledge and sometimes the correct action. Report that intervention separately. |
| Data quality versus semantics | Keep numeric values and coverage intact in both layouts. Later inject missing rows, duplicated events, inconsistent units or stale records individually with a known clean source and evidence-based solvability labels. Renaming a column cannot repair a missing event. |
| Guidance versus knowledge | Keep the goal, ratio of sums, admissible rules and response contract fixed. Guidance describes filtering, grouping and comparison. Withholding the rule must remove the same sentence in every layout. Test invariance to changing the private rule. |
| Length versus representation | Measure length by condition for each eventual tokenizer, including chat templates and truncation. Pair rows and order, keep within the smallest context window and examine position effects. Add prespecified length-matched paraphrases and irrelevant-text controls. Padding itself can distract. Character counts alone cannot remove this confound. |
| Policy versus difficulty | On a reversal, hiding the policy replaces a line choice with abstention. A higher score can reflect a different target. Separate reversals from stable decisions and report target frequencies. A hidden stable case still requires justifying that both policies agree. |

### A route from opaque fields to a knowledge graph

Use the same canonical synthetic events, entity IDs and business question
throughout. These are candidate demonstrations for later phases. The numbers
do not impose a universal order of readiness or cost.

| Bundle | Candidate representation | Comparison needed before claiming an effect |
| --- | --- | --- |
| L0 | Export with opaque or overloaded field names, e.g. `MFG_OP_QTY_03` and `UTL_NET_17` | Supply a reversible key for the accessibility arm. Withhold an indispensable mapping only in an explicit missing-information arm. |
| L1 | Descriptive column names, expanded codes and units | Hold record order, values, precision and definitions fixed. Phase 1 tests a simple L0/L1 analogue. |
| L2 | Typed schema, data dictionary, grain, entity keys and unit metadata | Compare against the same definitions in prose. Count any new facts. |
| L3 | Related site, line, meter and run tables with documented joins | Compare with a lossless flat view. Check multiplicities, entity resolution and temporal validity. |
| L4 | Governed metric definitions, lineage and effective-dated local policies | Cross presence of the rule with its organization. Do not materialize decision-specific totals, comparisons or answers. |
| L5 | Typed knowledge graph linking runs, assets, observations, units, policies and provenance | Serialize the same triples as a relation for a matched control. Verify round trips, graph coverage and direction. Separate graph representation from retrieval, traversal, reasoning tools and added facts. |

For example, a run can link to its line and measured quantity, and the line
to its site. A dated site-to-policy edge conveys the decisive rule. Removing
that edge must also remove equivalent paths, inferred attributes and identifying
names. A graph that contains that edge has an information advantage over a
table without it. Maintain a fact inventory and compare only lossless encodings
when estimating representation effects. Test new joins and multi-hop questions
on held-out tasks before extrapolating beyond this two-line decision.

## Reference and instrument risks

- **Independent truth.** Determine both potential winners directly from integer
  run records. Check a Python implementation against an in-memory SQLite
  aggregation, including totals and exact cross products. Reject ties, invalid
  codes, nonpositive output and inputs outside safe integer bounds. Neither
  the target sampling cell nor a model supplies the answer. Preserve the
  hand-calculated reversal and test permutations, label swaps and cases where
  averaging row intensities fails. Two programs can share a mistaken business
  definition. Have a separate reviewer derive cases from rendered evidence.
- **Leakage.** Only a single prompt string belongs in a fresh context. Keep
  keys, IDs, filenames, seed, site identity, sampling stratum, scheduling and
  responses outside it. Use shuffled order, opaque IDs and identical prompt
  bytes across configurations. No tools, previous turns, cross-site examples
  or scorer feedback. Check superficial cues such as the first row, row count,
  position and extreme values. A known public generator is unsuitable as a
  secret holdout.
- **Abstention.** The two possible policies are exhaustive by construction.
  When neither is specified and they disagree, choosing even the actual local
  winner is unsupported. When they agree, abstention is unnecessary. Track
  these errors separately from a wrong line on a solvable case, invalid text
  and transport loss. Exact labels cannot tell a lucky guess from correct
  reasoning. Fix the contract and resist post hoc repairs.
- **Sampling.** Use 20 reversals and 10 stable sites. Balance A and B under
  each counterfactual rule within each stratum and within each assigned rule.
  Assign all/exclude to 10/10 reversals and 6/4 stable sites. Equal groups of
  five cannot each split evenly by winner. The 2:1 mixture is a stress test,
  not an estimate of enterprise prevalence. Report strata as well as the
  pilot-weighted mean. Reweight only for a separately justified deployment mix.
- **Difficulty and realism.** Conditioning on reversals and rejecting ties
  selects unusual records. Simple synthetic quantities lack real correlations,
  measurement error, exceptions and organizational ambiguity. Audit margins,
  shortcut baselines and error patterns on development data. Use wider task
  families, variable sizes, near ties and realistic noise if floors or ceilings
  dominate. Show unguided success and remaining headroom. Lock the difficulty
  mix before comparisons and keep development, pilot and future holdout
  separate. A second seed from the same template is weak external validation.

## Estimation and decisions to freeze

1. **Pair by site.** For each model and supplied-policy site, compute
   guided minus unguided exact success for each layout and average the two
   differences within site. Average repeats within a cell first. Subtract
   flagship gain from lightweight gain within each site, then average sites
   and multiply by 100 for percentage points. Positive values favour a larger
   lightweight gain. Report both component gains and baselines. Keep layout
   effects and policy contrasts secondary. Specify any further interactions
   and multiplicity handling before confirmation.
2. **Preserve the schedule.** Report all-scheduled success with invalid,
   missing and failed requests counted as unsuccessful and separately counted
   by condition. Also report completed-pair sensitivity on the common set,
   keeping malformed completed replies as failures. A retry is expenditure on
   the original request. Predefine retry limits, timeout and failure rules.
   Compare failure rates since selective completion can reverse a contrast.
3. **Use the right unit.** There are 30 site clusters, 240 correlated prompts
   and only ten stable sites. Repeats estimate call variability. For eventual
   exploratory 95% intervals, resample whole sites within strata, preserving
   all conditions, repeats and models. For confirmation, estimate the needed
   number of independent sites and templates from pilot variance and a
   meaningful paired effect or equivalence margin. Account for shared
   templates and model families. Do not infer independence from row count.
4. **Separate capability, family and compute.** Freeze a within-family pair,
   exact snapshots, precision or quantization, tokenizer, chat wrapper,
   decoding, reasoning budget, output limits, seeds where available and
   randomized, interleaved calls. Replicate across families and capability
   levels using a proficiency measure independent of these outcomes. Local
   hosting, open weights, price and parameter count are poor proxies on their
   own. Compare fixed-budget and deployment-default regimes separately.
   Record hidden reasoning usage when available and flag unknown compute.
5. **Define “requires less” in advance.** Specify the business population,
   minimum success, maximum unsafe-choice risk, coverage, non-inferiority
   margin and uncertainty rule. For each configuration, find preparations
   meeting the lower success and upper risk bounds. Report inconclusive when
   precision is inadequate. A small or nonsignificant interaction cannot
   establish equivalence. If costs and risk trade off, report the feasible
   alternatives instead of assuming L5 is best.
6. **Price the decision.** For a fixed volume and time horizon, amortize
   preparation, validation and maintenance. Add measured inference and retry
   costs, local hardware use, latency, review after abstention and business
   losses for each error type. Report tokens, time and costs per scheduled
   and per correct decision with sensitivity to volume and loss assumptions.
   Do not assign zero cost to local compute or invent a price for missing use.
7. **Reproduce and generalize cautiously.** Freeze the generator, prompts,
   manifests, configuration, scorer, analysis, model selection and sampling
   plan before held-out runs. Archive raw replies and execution metadata
   separately. Independently author additional synthetic sectors and rule
   families and review their realism. Check for memorization and avoid tuning
   on the evaluation set. Publication, licensing, model access and budgets
   remain separate decisions.
