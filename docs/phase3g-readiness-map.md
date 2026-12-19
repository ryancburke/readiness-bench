# From opaque columns to knowledge graphs · Proposed L0–L5 experiment

**Decision for review.** Can a different model reach the required standard
with a cheaper data product? Which investments help both systems, and which
supply facts that neither model can recover? Estimate this for explicit
workflows and compute budgets. A model comparison alone cannot establish
the value of making an enterprise “AI-ready”.

**Status** · Design proposal, no L0–L5 generations or approved business
thresholds. It extends the [design review](design-review.md) and
[research programme](research-programme.md). The [protocol](../PROTOCOL.md)
retains its lightweight-versus-flagship guidance comparison. The following
local study is exploratory. All previous sites remain development evidence.

## What Phase 3G changes

[Qwen 14B](phase3g-results.md) got both comparison directions right
on 28/96 tables with ALL and 3/96 with NORMAL. Reversing rows under ALL
changed 14/16 higher choices while leaving the total score unchanged.
The policy had already been applied. In the next study, freeze named and
neutral equivalents before collecting answers. Wording and evidence order
must travel together across levels for a given presentation. Do not select
the best wording for each model.

Make three checks part of the review. Does the system choose the correct
line under **both** known policies when the winner reverses? Does it keep
its physical choice across meaning-preserving rewordings and reorderings?
Can it reverse that choice when the comparison direction actually changes?
Report all three alongside ordinary accuracy. A system can be consistently
wrong. Include correctness in every presentation as well as consistency.
If the sign of a proposed substitution changes under a matched presentation,
flag the result as presentation-sensitive and require fresh validation.

Evidence for substitution would mean that a model with less preparation
clears the business thresholds, stays within a prespecified margin of a
prepared comparator and survives these checks. A business case for
switching also requires lower total cost. A different outcome is equally
informative. Improved models may benefit *more* from certain investments.
Some investments may chiefly establish which policy is authoritative,
making a decision possible at all.

## Keep the business decision fixed

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

A or B sends a line for investigation. INSUFFICIENT requests human
resolution. The metric compares **ratios of sums**. A higher number is
the investigation target even if a lower intensity would be preferable
operationally. Review that wording with blinded readers before freezing it.
Keep one action per prompt. Filtering, entity resolution, calculation and
justified deferral each have separate diagnostic checks.

Start with a synthetic source of record. Each event has immutable identity,
meter, date, run type, energy and output. A meter can move between lines.
The applicable assignment must be valid at the event date. A line belongs
to a plant. A policy binding connects the plant, possibly through a parent
group, to a rule version in force on the reporting date. Include units,
scope, validity, source, authority and supersession. Each edition of the
experiment must declare precisely which of these determine the decision.

## Six versions of one data product

For the matched study, **all decision-relevant information stays recoverable
at every level**, including L0. Even the coded export has a separate key
and the necessary policy and relationship notes in its prompt. Otherwise
a poor L0 score could simply reflect an impossible task. Pair each step
within the same factory and keep everything outside that step fixed.

| Level | What the analyst receives | What the adjacent comparison tests |
|---|---|---|
| **L0 · Coded export** | Operational codes such as `MFG_OP_QTY_03`, `UTL_NET_17`, status `P/Q` and keyed assignment extracts. A compact, reversible legend and external notes supply meanings. | Baseline effort to decode fields. A genuinely undocumented export is a separate missing-knowledge case. |
| **L1 · Descriptive fields** | Replace those headers with `output_kg`, `energy_kWh` and status values with their names. Retain the same events, joins, order, precision and meanings. | Making meaning local to the value. Remove only the equivalent code lookup. |
| **L2 · Typed dictionary** | Organise the same field notes into a dictionary with types, units, grain, key uniqueness, valid codes and null semantics. | Locating and interpreting definitions versus finding the same definitions in prose. |
| **L3 · Explicit relationships** | Add a relationship map for the existing tables. Encode foreign keys, cardinality, time bounds and the path from meter to line to site. Replace the equivalent narrative links. | Finding the correct join path and date. No joined line is written into a run. |
| **L4 · Governed semantic layer** | Put the formula, inclusion classes, precedence, scope, source, revision and effective dates into named metric and policy records. Equivalent facts previously appeared as notes. | Locating the authoritative definition. No rule is selected or executed for the model. |
| **L5 · Ontology and knowledge graph** | Express entities, types, assertions, policy inheritance and provenance as linked, typed nodes and edges. Give dated relations their own IDs. | The practical change from a semantic layer to a graph view. Compare the graph separately to an isomorphic edge table before attributing an effect to graph syntax. |

These are six named implementations, with no assumption that a higher
number is better or more expensive. A business could build L4 without
renaming its physical tables. Report the full curve. The benefit of a step
can depend on which other steps are already present.

### A worked factory for reviewers

Development illustration only. Days use half-open intervals. At plant F,
M7 serves A on days [1,11) and B on [11,21). M8 serves B then A on
those same intervals. P means production and Q means changeover. The
rule valid for the reporting date, day 20, governs the whole period.

| Run | Day | Meter | Status | MFG_OP_QTY_03 (kg) | UTL_NET_17 (kWh) |
|---|---:|---|---|---:|---:|
| r1 | 6 | M7 | P | 100 | 100 |
| r2 | 7 | M8 | P | 100 | 150 |
| r3 | 13 | M8 | Q | 50 | 200 |
| r4 | 14 | M7 | Q | 50 | 15 |

Trace one assertion across all six renderings. L0 gives `r3,13,M8,Q,50,200`
plus the key. L1 labels 200 as energy in kWh. L2 identifies it as an
additive per-run measure. L3 states how to find the M8 assignment valid
on day 13. L4 places the eligibility rule under the plant's versioned
metric. L5 links r3 to M8 and describes an assignment node with meter
M8, line A, start 11 and end 21. The reader must still apply the date.
The assertion also has a provenance link in both graph and table versions.

**Private check, never supplied to a model.** Counting all runs gives A
300/150 and B 165/150, so investigate A. Excluding changeovers gives A
100/100 and B 150/100, so investigate B. With the binding removed, both
interpretations remain possible and the answer is INSUFFICIENT. A second
fixture changing r3's energy to 20 gives A 120/150 under all runs.
B then wins under both policies and remains justified without the binding.
These two controls expose both guessing and blanket deferral.

## Separate what an investment buys

| Experiment | Hold fixed | Change | Claim it permits |
|---|---|---|---|
| Matched L0–L5 | Every atomic fact, admissible world, calculation left to perform and target | Presentation and organisation as specified above | Accessibility in a fixed workflow |
| Information availability | Rendering, goal and observed measurements | Remove or restore one field key, policy binding or assignment. Also test conflicting notices of equal authority. | Value of recording a fact and knowing when to defer |
| Data quality | Meaning, procedure and original source of record | Introduce one stale record, duplicate, missing observation or unit error, then provide an auditable repair | Value of repair conditional on whether the problem can be detected |
| Procedure | Same goal, metric definition, evidence and output | Neutral description versus explicit steps, checked for equivalent facts and length | Value of guidance, including interaction with model and level |
| Upstream service | Same question, policy and original evidence | Resolve temporal joins, compute both candidate rates, then select the authoritative rate in separate arms | Value of shifting computation and selection into software |
| Actual investment path | Same underlying sites and workflow consequences | Progress from genuinely undocumented sources through data capture, governance, computation and serving | End-to-end utility, coverage and cost of bundles |

Only the matched and procedure contrasts belong in a claim about needing
less help on the same justified action. If new information changes that
action, report **resolvable coverage**, justified choices, review demand
and downstream loss separately. A high abstention score on an incomplete
export can coexist with little automation value. A role for intelligence
remains when the answer follows from other available paths.

### Give graphs a fair test

1. Include simple direct policies as controls and genuinely relational
   cases with reassigned meters, inherited policy, dated exceptions and
   irrelevant links. Include both short and long paths. Require a changed
   target or changed answerability when a decisive edge is changed in a
   designated witness case. Balance the location of that edge.
2. Define a finite ontology with classes, predicates, inverse directions,
   scope and declared inheritance rules. Encode the **same assertions**
   in the relational control, including node types, intermediate nodes,
   provenance, missing edges and equal-authority conflicts. Round-trip
   both to a canonical sorted fact inventory. Check multiplicities and
   compare admissible worlds as well as winners. A shared winner can hide
   a lost fact.
3. For the primary comparison supply all relevant assertions in context.
   Use bounded, explicit semantics for absence. A missing edge does not
   silently become a negative fact. If a reasoner materialises an entailment,
   supply the same closure to the comparator or make this a new intervention.
   Audit alternative paths, derived links, aliases and version IDs for leaks.
4. Later compare relational queries with graph traversal under matched
   retrieval budgets. Log queries, retrieved evidence, missed facts,
   latency, retries and final choices. Replay the exact retrieved evidence
   to separate retrieval success from interpreting it. A graph store,
   an ontology, a model reading triples and a tool-using agent are four
   different components.

A deterministic SQL or rules baseline must operate on the **visible**
evidence, with explicit ambiguity handling. Use a second independent
implementation with exact fractions to verify it. Compare both against
an authoritative calculation service on supplied cases. If direct software
already answers the decision reliably, include that option in the economic
comparison. A model might still help with free-form intake or explanations,
which would require their own tasks.

## Proposed sequence and size

**First gate, offline verification.** Write the fact inventory, independent
visible-text reader, SQL baseline and six renderers plus the graph control.
Build development cases with direct and inherited rules. Exclude the
example above from tests of generalisation. Keep answers and hidden
assignments outside model contexts. Require source-to-view round trips
and exact agreement of both evaluators in all
admissible worlds and counterfactual checks. Verify that changing a hidden
policy leaves every exposed byte unchanged. Include paired cases where
a visible change should and should not change the answer. Preserve a blinded
volunteer packet without model names, levels, keys or prior scores.
Have two independent readers solve each development form from its visible
facts and flag missing assumptions. Resolve disagreements and log changes
before freezing new templates. Use independent volunteers outside the
workplace.

**Second gate, proposed positive control.** The current local systems
struggled even with substantial preparation. Before spending thousands
of calls, check whether this design can distinguish them from shortcuts.
Use eight separate development tables with distinct, already-computed
rates and balanced winners. Cross three presentations (named policy,
equivalent neutral aliases, no policy language after eligibility has
been established), two directions and both row orders on all three
models. That is **288 possible future calls**. The omission changes
length, so treat it as a separate diagnostic. It cannot isolate a single
word effect.

Predeclare a diagnostic for a floor. A fixed letter or row cannot get
both directions right on a table. If neither member of the planned
model pair ever answers both directions correctly in both row orders
even on the plain rate comparison, investigate the response interface
and task difficulty on development data before interpreting any small
readiness gains. Report the failed version. Keep all models and wording
conditions in the record. A positive control is a feasibility check,
with no certification of business adequacy.

**Third gate, proposed local feasibility study.** If the instrument
passes review, select 48 fresh synthetic factories for a balanced
development study, distinct from all Phase 3 sites. Cross ALL winner,
NORMAL winner, first physical line and six option orders once each. This
gives 24 stable and 24 reversal sites. Balance path length, gap sizes,
status codes and what appears first across conditions. Keep the two
policy worlds per factory independent of any secret assigned policy.
Check what the selection rules themselves reveal as in the
[Phase 2C audit](phase2c-results.md). A new seed alone does not establish
external validity.

| Proposed block | Allocation across three local configurations | Calls |
|---|---|---:|
| Matched readiness | 48 factories × 6 levels × 3 rule states × 2 guidance states × 3 models | 5,184 |
| L5 relational comparison | 48 × 1 equivalent edge table × 3 rule states × 2 guidance states × 3 models | 864 |
| Presentation controls | 8 of the 48 × 6 levels × 2 supplied rules × goal only × 5 alternatives × 3 models | 1,440 |
| **Main study** | **2,496 calls per model, one generation per prompt** | **7,488** |

The rule states are include all, exclude changeovers and no recorded
binding. The guidance states are goal with the metric definition and
a matched version with explicit steps. The five alternate presentations
change one feature each. Rename entities, permute options, reverse evidence,
replace policy names by defined neutral aliases, or reverse the requested
comparison direction. Rebind the alias wherever it appears. Update the
letter key when renaming, then map physical choices back before analysis.
Only the direction probe changes the target physical line. The eight
sites cover each combination of two policy winners and first line once.
Analyse them separately. The positive control and main study together
would cost **7,776 generations** if both proceeded. Include equivalent
wording checks on the graph control before confirmation. This count excludes
any additional calls for such confirmation, quality defects, upstream
services, tools, multiple trials and frontier access.

Preflight token lengths with every native tokenizer. Record the locations
of decisive evidence, template overhead, truncation and reasoning allowance.
Choose a context that fits **all** renderings or reduce development case
size uniformly before freezing. Never truncate a graph selectively. Test
length-matched paraphrases and position swaps on development material.
Report residual length differences. Redundant padding can itself shift
answers. Use fresh contexts, one strict label contract, paired prompts,
randomised site order, balanced configuration block order, immutable
receipts and all-scheduled failure accounting. No hidden retries.

Keep Qwen 4B as the baseline, Qwen 14B as the within-family comparison
and Gemma 12B as a transfer check. Freeze checkpoint, quantisation, runtime,
chat template, decoding, reasoning mode, output cap and tool permissions.
These are three systems. They do not form an intelligence scale. For a
future flagship comparison, select models using separate held-out measures
of quantitative reasoning, instruction following and relational lookup
before seeing readiness scores. Record deployment location, open-weight
availability and model family separately. Replicate across several
families and generations before estimating a general capability gradient.
Hosted inference would need separate approval. Within each
snapshot, vary reasoning effort, verification, retrieval or calculator
access one at a time in later studies. Equal token limits need not imply
equal inference work. Report unobserved compute explicitly.

### What would count as substitution?

1. **Keep the protocol anchor.** For supplied rules, measure steps minus
   goal within each factory and model, averaged over the two policies and
   the L0/L1 layout pair. Subtract the comparison model's gain from the
   lightweight model's gain. A positive interaction means the baseline
   benefited more. The local analogue cannot settle the flagship question.
2. **Estimate investment effects.** For each model report paired L1−L0
   through L5−L4 gains on known rules, separately by guidance, plus L5
   versus the edge table. Compare gains between models on the same sites.
   Show gains, losses, starting accuracy and headroom. Report stable and
   reversal strata, joint success under both supplied policies, and
   all-three success including UNKNOWN. The same letter twice can score
   half marks on reversals and never solve both.
3. **Test actual replacements.** Nominate a candidate comparison before
   any outcomes. For example, compare Qwen 14B at L2 with Qwen 4B at L4
   under the same goal-only conditions. For the graph investment, compare
   an alternative at L4 with the baseline at L5. Include both models at
   both levels to separate upgrading the model from changing the data.
   Also compare each configuration with the deterministic alternative.
   Hold workflow mix, policy availability and the response contract fixed.
4. **Require absolute performance and risk limits.** Before confirmation
   agree on minimum supplied accuracy, minimum joint reversal success,
   stable hidden success, maximum unsupported action on ambiguous cases,
   maximum unnecessary review, unavailability and latency. Report
   unsupported-or-unavailable risk too. A timeout cannot earn credit for
   deferring. Both systems must pass every agreed absolute screen.
5. **Require a paired margin.** Let ΔA be candidate minus reference exact
   success and ΔU the difference in unsupported action rates on ambiguous
   sites. A non-inferiority claim needs simultaneous lower(ΔA) > −δA
   and upper(ΔU) < δU for tolerances fixed by the decision owner. Literal
   equivalence needs both ends inside agreed two-sided margins. A wide
   interval containing zero leaves the claim open. A cheaper system that
   fails the safety floor fails substitution.
6. **Find the minimum honestly.** Mark each cell pass, fail or unresolved
   with simultaneous bounds. A lower unresolved option blocks a claim of
   minimum required readiness. Keep non-monotone results and identify the
   cheapest passing option separately. If no system qualifies, report that
   the experiment found no adequate option.

Use the factory as the experimental unit. Pair all model, level, instruction
and policy responses before aggregation. Keep alternates and retries
nested within the site. Report complete-pair and valid-only sensitivities
with denominators, plus all failures. For development, resample entire
factories within stable/reversal strata. For confirmation, preselect the
claim family and simultaneous bounds. Simulate power under realistic
within-site correlations and adverse event rates. Reserve unseen factories,
generator and template families. Retain the full ancestry of each site in
one split. Estimate generalisation across templates or domains only with
replication at those levels.

**Why 48 is a feasibility study.** Even zero unsafe choices in 24 independent
ambiguous sites leaves a one-sided 95% binomial upper limit of about 11.7%
for a single fixed comparison. That best-case calculation assumes independent
representative sites. More presentations of those same sites cannot close
this gap. The [statistical plan](statistical-analysis-plan.md) discusses
sample size, multiplicity and the limits of selected synthetic cases.

## The investment decision

For a fixed horizon, define F as incremental preparation, validation,
governance and maintenance costs. Define v as expected cost per decision
for serving, inference, tools, human review and residual losses **after**
review. Include amortised local hardware and energy where measurable.
Use the same currency and horizon and avoid double-counting shared assets
or review. Compare only configurations that satisfy the agreed constraints.

    average cost at volume V = F / V + v
    break-even volume for extra preparation = (F_more − F_less) / (v_less − v_more)

If the additional fixed cost is positive and the per-decision saving is
zero or negative there is no positive break-even volume. Show uncertainty
over workload mix, review capacity, cost of missed investigations, human
error and reuse across decisions. Mark each input as measured or assumed.
No monetary return was measured in this research. Timing of a local model
alone cannot price an ontology.

**Recommended next deliverable.** An offline development packet with
the six matched views, equivalent edge table, a reversal and a stable
example, two independent evaluators, rejection tests for hidden-information
leaks, blinded human forms and a token-budget report. Review it before
authorising any of the prospective calls. Keep the original question,
absolute decision standards and replacement comparisons visible in that review.
