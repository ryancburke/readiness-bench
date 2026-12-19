# Phase 3F · Which parts of the decision travel together?

Exploratory extension of [Phase 3E](phase3e-results.md) at `6b13099`.
The research question remains whether stronger models can reach equivalent
business decisions with less preparation or procedural support. This
diagnostic asks whether the models can select a rule, compare two ratios,
act on supplied rates and handle missing knowledge in the same factories.
It cannot reveal an internal reasoning trace or establish equivalence.
The original Qwen and Gemma results are known. Reusing the 48 sites
allows matched analysis and rules out claiming a new validation sample.

## Retrospective audit

Re-score all three [pinned archives](../readiness_bench/phase3f/pins.json)
against the original Phase 3D panel. Keep all six combinations of header
style and calculation level. Each factory supplies three separate actions
on exactly the same evidence, under ALL, NORMAL and UNKNOWN. For every
combination tabulate the complete action triplets and distinguish two
correct supplied answers, a repeated line, two different lines in the
wrong order, deferral and unavailable responses. On reversal sites check
whether the model abstained even when it got both known decisions right.
On stable sites check whether it chose the common winner.

Also calculate a mechanical consistency check. If both supplied responses
are lines, keep their common line on agreement and abstain on disagreement.
Otherwise mark the check unavailable. Compare this computed action with
the observed UNKNOWN response and the target. Preserve unavailable cases
in scheduled denominators. An apparently correct abstention can arise
from two wrong conditional answers. This calculation uses two existing
responses and is explicitly a simulation, never a new model reply.

## Component study

Freeze 48 sites × 12 tasks and policy combinations, plus three separate
alternate presentations for all 12 on the original eight sensitivity
sites. This gives 576 main + 288 sensitivity calls per model, 864 each
and 2,592 maximum if authorized. Use all cases with no response-based
selection. Keep the two original Qwen workers and the Gemma worker,
including their model snapshots, templates, isolation and native stops.
Generate no new baseline runs. The following comparisons stay paired by
physical site, rule, presentation and response order.

| Task | Rule states | What the model sees and must do |
|---|---|---|
| route | ALL and NORMAL | Select the rate column with the named policy. A and B label columns in a lookup table. Numeric rates are incidental. This tests matching a supplied policy to a column. |
| totals | ALL and NORMAL | Choose the line with greater total kWh divided by total kg, given eligible totals for each line. |
| single | ALL and NORMAL | Choose the line from two already computed official rates. No policy selection or division is necessary. |
| compact | ALL, NORMAL and UNKNOWN | Select from two candidate rate columns with a descriptive explanation of the table. |
| guided | ALL, NORMAL and UNKNOWN | Same table and question with a length-matched instruction to compare the applicable column or check both when the rule is absent. |

The four decision tasks retain the original energy intensity question.
No earlier answer is supplied to a model. The lookup response has a
different meaning. Never pool its accuracy with line choices. Compare
single minus totals, single minus compact and guided minus compact under
both supplied rules. Compare guidance under UNKNOWN separately for
stable winners and reversals. The single-column manipulation changes
available distractors and context length. The guided comparison holds
the full numeric table and token count fixed for each tokenizer.
It is a comparison of two wordings, including any salience effects.

Use the original generator and SQL plus integer verification. Re-read
the visible numbers independently. Check three-decimal rates preserve
winners. For totals the higher energy alone identifies the winner in
exactly half of cases per rule. Preserve the six answer orders, two
winners per rule and first-line balance. On route, cross the ALL
column alias and first displayed column within each order and stratum.
Reverse aliases, exchange A/B in options or reverse evidence order one
at a time on the same eight sites. The aliases map to columns on route
and physical lines elsewhere. Use seed 36001 for new layouts and order.

## Estimation and interpretation

Use all scheduled calls, exact A, B or INSUFFICIENT after trimming only
outer ASCII whitespace (space, tab, CR and LF). Invalid, failed,
interrupted and missing replies count as unsuccessful. Report actions,
unsupported choices, unnecessary abstentions, joint policy success and
correctness under all three states. On reversal sites, following a fixed
letter earns one of two supplied points and zero joint successes.
Report both-correct pairs and changes under alternate presentations,
mapping labels back. Separate abstentions from physical consistency.

Calculate paired gains and losses and completed-pair sensitivity.
Use within-factory averages over both supplied rules before comparing
gains across configurations. Use 2,000 stratified whole-factory
resamples, seed 23002. Keep presentation checks separate. Flag sign
changes and constant intervals. Do not rank general model capability
or treat repeated prompts as independent observations. This panel
cannot identify the isolated effects of training, inference budget,
ontologies or graph traversal. No thresholds for business adequacy,
relative cost or statistical equivalence are set from these data.

## Execution boundaries

Human review is pending. The [worksheet guide](phase3f-review/README.md)
provides a separate route to independent input. Use the review to
identify ambiguity before a future confirmatory study. Keep study
design, cost assumptions and acceptance thresholds distinct. A decision
to run exploratory diagnostics would leave those questions open.

Only run a live block with authorization. Preflight every native chat and
match the independently encoded receipts. Use only a fresh isolated
user prompt per call, no tools, history, network or retry. Greedy,
seed 31001, 2,048-token context and 32 generated tokens per call.
Check identity, 12 GiB worker peak guard, 90 seconds per call and
45 minutes per configuration after preflight. Run one model at a time.
Stop on technical failure and keep every ledger reservation. Use
separate output directories, no extra probes or tuning.
