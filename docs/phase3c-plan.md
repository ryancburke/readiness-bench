# Phase 3C · Where do the decisions break down?

Exploratory diagnostics only. [Phase 3B](phase3b-comparison-results.md)
found near-fixed-letter performance and presentation sensitivity. The
original question remains whether a more capable configuration needs
less preparation or guidance to reach a specified standard. Here we ask
which narrower tasks these two existing configurations can perform and
how consistently they follow the same physical line. Independent human
review remains pending. No new model selection or adequacy claim.

## Frozen panel

Use the [site generator](../readiness_bench/phase3c/design.py) with
seed 33001. Generate 24 new six-run synthetic factories with the Phase 3B
meter reassignment mechanism. Fit no data to observed responses. The
smaller relative gap under the two policies is at least 10% and below
60%. Each policy applies at 12 sites. Half have the same winner under
either policy. The remainder reverse. SQL joins and integer comparisons
check the source facts. An [independent parser](../tests/test_phase3c_evidence.py)
reconstructs the target, first line and answer order from each prompt.

| Skill | Prompt or matched pair | What is supplied |
|---|---|---|
| Field interpretation | `coded` and `named` | Actual and target intensities with either a codebook or literal headers. Select the higher actual value. |
| Relationship lookup | `join` | Follow a run ID to a meter and then a line with the mapping already resolved for that day. |
| Temporal assignment | `dated` | Resolve the same query using four half-open validity intervals. Twelve before and twelve after or at the change, including six on the boundary. |
| Policy application | `policy` | Both candidate rates and the applicable rule. Report stable and reversal results separately. |
| Aggregation | `sum` and `grouped` | The same eligible line-labeled rows. Compare total kWh or the ratio of summed kWh to summed kg. The questions can have different winners. |
| Precomputed comparison | `totals` and `rate` | For the same eligible runs compare ratios from totals or directly compare rounded rates. |
| Missing knowledge | `missing` | Same table as `policy` with only the rule withheld. Abstain on reversals and choose the common winner on stable sites. |
| Complete decision | `R0` and `R2` | Phase 3B coded extracts with key and typed relations, goal only, on these new records. |

The `join` query concerns a normal run from the official winning line.
The second reading is a distractor. Neither an intensity nor the
selection rule for that query appears in the lookup prompts. Rates
are rounded to three decimal places and verified to retain the winner.
Target intensities are synthetic distractors. Taking the target column
in place of actual, the largest individual reading in place of a sum,
or the largest total energy in place of intensity succeeds on 12/24
base cases each. These constraints shape a challenge set. They do not
estimate the frequency of such cases in business data.

Each of the eleven decisive tasks crosses the winning line, the first
evidence line and all six answer orders. Each hidden stratum has two
copies of every order with opposite first lines. For slots 1, 2, 7,
12, 13, 14, 19 and 24, change one feature at a time for every task.
Exchange the physical line labels, exchange A and B in the options, or
reverse the line groups in the evidence. Keep INSUFFICIENT explicit.
The same eight sites are used across all three changes. The main panel
has 288 calls per configuration. An additional 288 diagnostic calls per
configuration stay outside primary counts. Never treat them as new sites.

## Execution

Use only the two Phase 3B workers and local snapshots, including the
14B non-thinking template. Check complete worker identity, network
and filesystem isolation, schedule fingerprints and all native token
receipts against [pins](../readiness_bench/phase3c/pins.json). The only
model input is one fresh user prompt. No tools, history, answer keys,
prefix reuse, external inference, probes, tuning or retries. Use one
model at a time, the same shuffled schedule, 32 output tokens, greedy
decoding, seed 31001 and a 2,048-token context. One attempt per cell.
Maximum 576 per configuration and 1,152 total. Stop on isolation,
identity or input drift, invalid receipt, 12 GiB worker guard breach,
90 s request timeout or 30 minutes per block. Preserve incomplete
blocks. Do not retry failed slots. Report natural stops, length caps,
tokens, latency, peak memory and missing or invalid responses.

## Analysis fixed before generation

- Count exactly A, B or INSUFFICIENT with only surrounding ASCII space,
  tab and line breaks trimmed. Score all scheduled actions. Invalid,
  missing and failed requests count as unsuccessful. Preserve raw text.
  Distinguish unsupported choices on ambiguous cases from unnecessary
  abstentions. Report both models per task, including action concentration,
  first evidence and first option counts. A format pass is insufficient.
- For each task estimate 14B minus 4B on the same 24 base sites. Within
  each model estimate named minus coded, resolved minus dated mapping,
  totals minus grouped, rate minus totals, rate minus supplied policy,
  R2 minus R0 and grouped minus R2. Show paired gains and losses and
  difference in gains (4B minus 14B). These are task contrasts. Some
  change information processing, token count and wording together.
  A correct output does not imply a particular internal computation.
- Use the existing 2,000-draw stratified whole-site bootstrap, seed
  23002. Keep all tasks, variants and both models together within site.
  Retain degenerate intervals. No multiplicity-adjusted inference,
  significance threshold, absolute readiness cutoff or equivalence claim.
- On the eight-site subset, map choices back after relabeling. Report
  physical consistency on decisive pairs, both correct, both wrong,
  paired gains and losses, unavailable pairs, and dual abstentions
  separately on ambiguous pairs. Check whether a model ranking or the
  direction of a gain changes across presentations, including when
  the base difference is zero. Compare strengths using performance
  and stability together. Stop for review after both configurations.
