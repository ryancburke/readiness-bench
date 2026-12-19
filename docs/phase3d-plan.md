# Phase 3D · The same business decision under three readiness interventions

Exploratory extension of [Phase 3C](phase3c-results.md). The business
question is identical in every request.

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

The target remains a line or INSUFFICIENT. Keep the metric, date
convention, admissible rules, abstention instruction and lack of
procedural steps fixed. No new model. No real company data. No claim
that either configuration meets a minimum standard. Human review is pending.

## Crossed design

Each of 48 fresh synthetic factories receives all 18 combinations.

| Dimension | Levels | Isolated change |
|---|---|---|
| Semantic presentation | Coded, named | Replace only the three table headers. Both receive the same complete field key. |
| Computational preparation | Raw, resolved, rates | At the first step fill the run's physical line from the dated meter relationship. At the second also fill the line intensities under both policies. Keep every source row visible. |
| Business knowledge | UNKNOWN, ALL, NORMAL | Change one token stating whether all runs count, only normal runs count or the local rule is unknown. |

The semantic comparison measures accessibility with meanings available.
A missing definition would change availability. The computational
steps are nested, independently crossed with schema and business rule.
Neither calculation uses the official policy to choose a column.
Rates are rounded to three decimal places. Require that this preserves
the exact decision in each world. Keep both policy columns present in
all cells. Do not mark the winner. No tools, graph traversal or executable
query access. Each site has identical token counts across treatments and
permutations for a given tokenizer. Token equality does not neutralize
wording, placeholder or salience effects.

The [generator](../readiness_bench/phase3d/design.py) uses seed 34001.
Each factory has six production records with meter readings and four
interval assignments. There is one normal run either side of the change
and one changeover per line. Each policy gap is 10% to under 60% of the
higher rate. Balance agreement with the larger total kWh shortcut at
half the sites within each policy and stratum. Verify via SQL, exact
integer comparisons and [independent parsing of all public prompts](../tests/test_phase3d_evidence.py).
These constraints limit generalization to other populations.

The base is the Cartesian product of six answer orders, two ALL winners,
two NORMAL winners and two first displayed lines. Each order and first
line therefore sees every winner pair. Twenty-four sites have the same
winner under both policies. The other 24 require abstention when the
policy is unknown. Each site receives both counterfactual rules and
one identical-evidence unknown case per schema and calculation level.

Eight fixed sites (1, 10, 19, 28, 37, 46, 7, 16) span all eight combinations
of the two winners and first line. Repeat all cells with each of three
separate changes. Exchange A and B on physical lines, exchange those
letters only in the answer list, or reverse assignment and rate groups
together. Preserve run order. Map entity swaps back before assessing
physical agreement. Report both correct, both unsuccessful, gains,
losses, changed decisions, unavailable pairs, and dual abstentions
on ambiguous cases separately. Keep alternate presentations out of
primary accuracy.

## Fixed analysis

Count correct scheduled actions after trimming only surrounding ASCII
space, tab and line breaks. Invalid responses, missing records and
failed attempts remain in denominators. Report every cell with actions,
stops and availability. On UNKNOWN, distinguish stable-site accuracy,
unnecessary abstentions, reversal-site abstentions and unsupported
choices. Under the two known policies also count joint success on the
same factory, especially when the correct decision must switch. Count
success on all three rule variants. Always choosing one line can score
50% with policy provided and cannot solve both worlds on a reversal.

1. For each model estimate the named minus coded gain averaged over
   the three computation levels with policies supplied. Estimate
   resolved minus raw, rates minus resolved and rates minus raw
   averaged over both schemas with policies supplied. Weight ALL and
   NORMAL equally within each site.
2. Estimate supplied minus unknown exact-action accuracy averaged over
   schemas and calculation levels. The justified action can change,
   so this measures decision quality with additional evidence. It
   cannot be interpreted as a pure change in reasoning. Report how
   semantic and computation gains interact and how the knowledge
   effect changes by schema and computation level.
3. For each effect report 4B minus 14B gains. Positive indicates a larger
   benefit for the smaller configuration. Also compare models in each
   cell and measure substitution on supplied cases as 14B coded raw
   minus 4B named with rates. Set no equivalence or adequacy margins
   after seeing scores. Use all requested cells. Report paired gains
   and losses for single-cell contrasts and completed-pair sensitivity.
4. Calculate exploratory 95% percentile intervals over 2,000 stratified
   whole-site draws, seed 23002. Keep both models and all conditions
   together and flag constant resamples. Check the same effects on
   the fixed eight sites under each presentation. Flag differences
   spanning both signs, including when the base value is zero. No
   multiplicity-adjusted inference or ranking of general intelligence.

## Execution

The [pinned schedules and receipts](../readiness_bench/phase3d/pins.json)
fix 864 main and 432 additional prompts per model. Maximum 1,296 per
model, 2,592 total. Only the local Phase 3C Qwen 4B and 14B workers,
one at a time. Unchanged greedy decoding, no thinking generation,
seed 31001, 2,048-token context and 32 generated tokens per call.
Fresh user text only. Verify worker identity, network and file isolation
and exact chat tokens before generation. No retries, extra probes or
replacement ledgers. Stop on identity drift, isolation or receipt errors,
12 GiB worker guard breach, 90 seconds per request or 60 minutes per
model after preflight. The longer block limit accommodates the larger
fixed panel. Record all scheduled states, tokens, latency and memory.
Stop for review after both models.
