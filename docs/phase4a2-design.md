# Phase 4A.2 · Would a better model let us invest less in the data?

**Design for review.** Phase 4A.1 is closed as a bounded structural exercise. The new design has a zero generation budget. It has no model or human results. The [decision receipt](phase4a2-evidence/decision.json) stops the process here.

[Closure and initial choices](phase4a2-decisions.md) · [Analysis, risk and economics](phase4a2-analysis.md) · [Reader protocol](phase4a2-readers.md) · [Rebuild the review](phase4a2-replay.md) · [Machine-readable design](../readiness_bench/phase4a2/design.json)

## The decision we want to inform

Imagine an operations team with a typed dictionary considering a centrally governed metric catalogue. Could a different model using the existing dictionary give equally dependable decisions at lower total cost? Would either configuration beat a maintained rules service? A graph investment is a second comparison. It needs its own case for incremental value.

**Primary protocol question.** On supplied policy, how much more does the lightweight configuration benefit from explicit steps than the flagship, averaged within factory over L0 and L1? Retain the [original estimand](../PROTOCOL.md). The Qwen 4B and Qwen 14B pair is a local rehearsal of this contrast. Gemma 12B provides a cross-family check. None of these comparisons identifies a general intelligence gradient.

**Distinct readiness question.** At fixed guidance, how does the effect of each representation change differ by model? For the nominated replacement compare 14B at L2 with 4B at L4, both goal-only. Inspect all four corners, including 4B at L2 and 14B at L4. The upgrade effect at fixed data, the preparation effect at fixed model and the end-to-end substitution difference answer different questions. A smaller preparation gain may reflect saturation, inability to use either input, or sensitivity to wording. Require absolute adequacy, risk, robustness, a paired margin and lower total cost before recommending substitution.

**Transfer question.** Compare 14B at L4 with 4B at L5 as an exploratory graph example. Repeat the same four-corner logic. Treat the graph versus edge format as a separate comparison. Before claiming anything about a flagship, nominate and freeze that configuration on external-to-this-study criteria, replicate across families, and specify reasoning, tools and compute. Parameter count, family, hardware location, open-weight access and inference effort are distinct attributes.

## Fixed business task

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

A or B sends that line for investigation. INSUFFICIENT asks a person to resolve the evidence. The decision concerns the official ratio of sums. A line with high intensity may have little recoverable spend. There is no claim of causal waste or optimal allocation of capital.

1. Match each of eight readings to the one assignment of its meter on the **run day**. More than one reading can occur on a day. Consecutive assignments can renew or switch. Half-open intervals include their start and exclude their end.
2. Select the plant's parent on the **report day** via dated membership H1 or H2. Apply that scope and the notices valid on that day to the entire reporting period. Direct plant rules take priority even over disagreeing parent notices. Ignore the other group. Rule names may be neutral aliases. ALL includes production and changeovers. NORMAL includes production.
3. For each admitted rule, use exact eligible sums. No applicable notice and conflicting highest-priority rules each admit both policies. Choose a line only when every admitted interpretation selects it. A ranking tie or empty eligible line is outside the core and remains covered by the frozen numerical diagnostics. Response failures are never decisions to defer.

## How to inspect the design

Open the generated coordinator page locally. It contains answers. Start with factory **35** and use the comparison selector. The eight review factories were designated by the schedule. The examples below are deliberately chosen after generation to illustrate mechanisms.

| Select | Check before opening the reference |
|---|---|
| Dictionary and governed metric | L2 and L4 should reach the same action from different documentation. Look for an accidentally selected rule or line. |
| Parent dispute and plant override | One plant notice becomes current. The previously disputed parent cannot block the plant. Repeat on factory 5, where both rankings agree. |
| Dated membership | Changing the shared interval boundary switches the applicable group. Factory 35 moves from A to B while its readings stay fixed. |
| Semantic layer and graph, then graph and edge list | Follow the same run through the roster, membership and notice. Check the different input lengths. |
| Change a rule definition | All visible notice labels stay fixed while their definitions change. Check the exact answer on each side, even when it stays the same. |
| Repair a disputed reading | On factory 35 the pending record requires review. Accepting the east log gives B and accepting the west log gives A. On factory 7 either repair supports B. |
| Move calculations upstream | Check which work the service did, what the reader still has to do and whether the two candidate rows reveal an official choice. |
| Compute under each possible policy | Each hypothetical question supplies a rule solely for the calculation. Neither establishes that the policy is authoritative. |

## Seven matched presentations

| View | Concrete implementation | Narrow interpretation of the comparison |
|---|---|---|
| L0 | Operational headers such as MFG_OP_QTY_03 and UTL_NET_17, P/Q and a complete reversible legend. The assignment and plant extracts are documented. | Cost of decoding a documented export. No inference about undocumented fields. |
| L1 | Units and status meanings appear directly on fields and rows. | Localisation of meanings and removal of the legend. |
| L2 | Typed dictionary, required values, additive measures, observation grain and identifiers. | Structuring equivalent field notes. |
| L3 | Explicit relationships and temporal join criteria including cardinality. | Structuring the join instructions. The reader still resolves all dates. |
| L4 | Formula, rule catalogue, scope, source, authority, owner, unit, grain, revision V3 and validity interval as governed records. | Reading an authoritative metric specification. No automatic metric execution, stewardship workflow or competing metric versions. |
| L5 | Typed graph with run, meter, assignment, line, plant, dated membership, group, notice, rule, metric and revision nodes. | Interpreting a bounded graph supplied in full. Every time-sensitive link remains to be resolved. |
| EDGE | Identical ordered assertions as individual subject, predicate and object rows. | Separating graph grouping from assertion content. Neither format runs a graph database. |

The same owner, dates and membership semantics appear in prose at lower levels. V3 is a constant revision and cannot test choosing among versions. Each matched view must return the same complete facts, permitted worlds and action. The graph reader checks typed assertions and multiplicity. The dated relation replaces the direct parent link. A reader materialises the active relationship only after parsing the public records. The private ticket calculation already knows the physical line and applicable authority. Exact fractions and SQLite check all admitted interpretations.

The six levels are named interventions. A business can adopt a governed metric without renaming all its columns. Avoid averaging them into a maturity score. The graph format changes grouping, syntax, length and position. Its advantage over the edge list alone would say little about ontology construction, discovery or the return from a traversal service.

## Keep the mechanisms apart

| Family | Scope per configuration | What can change |
|---|---:|---|
| Matched actions | 48 × 7 views × 6 states × 2 guidance settings = **4,032** | Estimates of representation and guidance use the same authority state. Missing policy, inherited conflict, inherited ALL/NORMAL and plant ALL/NORMAL over a dispute are separate states. |
| Presentation and semantic controls | 8 × 2 inherited rules × 7 views × 9 changes = **1,008** | Swap line identity, rotate options, reverse events and assignments, use named rules, reverse comparison direction, move notices, reword the question, exchange rule definitions or move the membership boundary. |
| Component questions | 8 × 7 × (6 authorities + 4 observed metrics + 4 conditional metrics) = **784** | Independent authority questions and exact totals with rounded rates on the identical evidence body. Two conditional calculations per unresolved state. |
| Upstream services | 48 × 6 states × 2 outputs = **576** | L4 goal-only. Add dated joins, then both sets of candidate totals without selecting the policy. Retain all original records. |
| Measurement repair | 48 × 3 verification states = **144** | Separate L4 goal-only histories under group ALL. One energy reading is quarantined. Both admissible logs are visible. Compare pending with each possible verified resolution. |

Only the matched actions enter the guidance and readiness estimates. The other four families are diagnostics. Compare missing with each supplied inherited rule within factory as an information intervention. Report the change in answerability and justified automation. An unresolved input can deserve a correct deferral even when a repaired input deserves a line. Each pending reading has both possible repairs, without a secret favoured completion. Do not compare the quarantined history to its unmodified core as if a single flag differed. It is the pending and verified log pair that isolates repair.

The service outputs intentionally materialise facts derivable from the same evidence. The measured contrast includes the extra text. Supplying an already selected action would turn this into answer copying. Undetectable corruption, capture of missing records, retrieval, automatic selection and executable governance remain separate future studies.

## Sampling, controls and observed design properties

- **48 exposed factories, two mechanisms.** Dispatch starts from four days with paired readings and constructs the roster. Calendar constructs intervals first and samples readings across seven days. The predecessor used eight distinct days. Each block has 24 factories, crossing four ordered policy-winner combinations with six answer orders once. Each near/wide margin combination has six sites per block, split equally between the two question wordings. Near gaps are positive and at most 3% of the larger intensity. Wide gaps run from 5% to 65%.
- **Draft correction.** An initial rehearsal put one reading in every interval. That made sorting too informative. In the revised schedule an independent stream can reassign a ticket to a second meter already recording the same physical line on that day. This precedes statuses and quantities. A local comparison preserved the days, physical lines, energy, mass and statuses. Now 17 dispatch and 18 calendar factories have empty and multiply occupied intervals. The remaining 13 retain one reading per interval. No outcome-based seed search was performed.
- **Priority regression.** The previous mistaken procedure can now choose the wrong authority on both plant overrides in every factory. It defers needlessly on both overrides in 12 reversal factories per block. In the other 12 it can still choose the correct line. Use the independent authority probes to check this distinction. Missing policy and group conflict cannot be treated as independent measurements of the same uncertainty.
- **Balance.** In each block, view and guidance setting, the 144 actions have 60 A, 60 B and 24 deferrals, with 48 correct positions in each slot. All 2,016 guidance pairs change only the instruction line. The service and control subsets are deliberately unequal in scope. Correct-position balance does not guarantee immunity to answer preferences within every subgroup.
- **Repair and calculation.** Of 48 pending readings, 29 require deferral and 19 still support a decision. A total-energy comparison fails 45 of 96 physical policy rankings. Averaging the run ratios fails 28. These are deterministic stress checks on selected synthetic data.
- **Context.** All 19,632 native counts fit within 2,048 tokens with 96 reserved. The largest uses 1,671, leaving 281. Guidance and authority lengths match within cases for all three snapshots. L5 adds exactly 586 tokens on Qwen and 591 on Gemma over L4. EDGE adds 244 and 245 more. This makes length and representation inseparable by regression in the current panel. Estimate the practical presentation effect. A claim about structure itself requires new matched-length variants, independent paraphrases, evidence position swaps and sensitivity to redundant padding. Never truncate a graph to obtain a match.

[Audit counts](phase4a2-evidence/audit.json) · [Token ranges](phase4a2-evidence/budget.json) · [Full manifest](phase4a2-evidence/manifest.json)

## Limits and the next design decision

The fresh generators share a quantity sampler, vocabulary and selection rules. All histories have eight runs, four meters, two lines, one plant, two groups, one metric revision and a constrained timing grammar. The two wordings differ in the question. They share the evidence renderer. A hand-coded rule can exploit these regularities. Repeated exposures, aliases and graph variants cannot turn 48 factories into a large sample. Simultaneous events prove separation from the previous event histories. They do not prove external validity.

For confirmation, commission a separate implementation and unseen text templates before generating a held-out sample. Include variable record counts, natural workloads without winner quotas, multiple publication and effective dates, unused and repeated intervals, competing revisions, conflicting and absent records, changing group depth and nuisance paths. Hold out entire factories, templates and generator families. Check overlaps on canonical event signatures, aliases, row permutations and source-line exchanges, ignoring IDs. Preserve a list of all exposed examples and edits. Have a separate custodian lock the generator, seed commitment, model versions, analysis and sample allocation before release. Generate once. Audit without tuning, retire contaminated or defective draws publicly in the research record, and require a new freeze for replacements. Keep balanced stress cases separate from any deployment-weighted sample. No confirmatory seed or corpus exists here.

A second decision should test real investment relevance. For example, with one available investigation slot, choose the facility with the largest expected avoidable cost after normalising product mix, validating tariff dates and deducting inspection and downtime costs. Permit review when the evidence cannot establish the best positive option. Require a second independent optimisation and an agreed loss function. This is a proposed extension. Keep the energy-intensity anchor unchanged.

**Before inference** review the examples, denominator choices, comparative margins, workflow costs, sample feasibility, human clarity and proposed model configuration. Decide separately whether to authorise only the small interface check in the [analysis plan](phase4a2-analysis.md). The CLI cannot initiate a run.
