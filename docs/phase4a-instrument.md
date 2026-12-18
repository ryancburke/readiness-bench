# Phase 4A · Can we vary data readiness without changing the decision?

**Ready for instrument review. No inference has been run.** The current
development version is `phase4a-v2`. It renders a single synthetic
business decision seven ways, including six readiness levels and a
relational control for the graph. Every view has to support the same
decision from the same evidence. Code, example forms and recorded
token counts are available for inspection. Human clarity review is pending.

[Reproduce locally](phase4a-replay.md) · [Review instructions](phase4a-review.md)
· [Development manifest](phase4a-evidence/v2/manifest.json) ·
[Token report](phase4a-evidence/v2/budget.json) ·
[Original proposal](phase3g-readiness-map.md)

## The question we can eventually answer

Do more capable configurations need less prepared data, semantic enrichment
or guidance to achieve equivalent business decision performance? A useful
investment comparison requires systems that clear an absolute reliability
standard, meet a prespecified comparison margin and have an observable
cost difference at the expected workload. The [original guidance
interaction](../PROTOCOL.md) remains the protocol anchor. This phase tests
the measurement instrument only.

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

A or B designates a line to investigate. INSUFFICIENT asks for a decision
to be deferred. All measurements are synthetic. Each factory has six runs
over days 1–20, with two production runs and one changeover per physical
line. A meter serves exactly one line at a time. Two meters change lines
partway through the period. Every factory has a run on a transition day.
All date intervals include their start and exclude their end.

1. Establish the line for each run at its event date. Resolve policy notices
   at reporting day 20 for the whole period. An active plant notice overrides
   the parent group's notices. Ignore unrelated groups, expired notices and
   future notices. Equally authoritative conflicting rules or no applicable
   notice leave both possible.
2. ALL includes both statuses. NORMAL includes production only. For each
   admissible rule, compute the exact ratio of eligible **sums** per line.
   Quantities and denominators are positive. Exact ties are outside this
   version. Bad records, unknown codes and damaged intervals fail validation.
3. Return a line only if it wins in every admissible world. On 48 factories
   the two policy winners agree. The other 48 require deferral when the
   policy cannot be established. A response matching one possible winner
   on an ambiguous case would be an unsupported decision.

## Six levels and a graph control

| View | Presentation | Transformation under test |
|---|---|---|
| L0 | Operational extracts with codes such as `MFG_OP_QTY_03`, `UTL_NET_17`, P and Q | Resolve a supplied one-to-one legend, even when familiar abbreviations or status initials are misleading. |
| L1 | Field names, units and status words directly in the tables | Move the same meanings to the fields. Remove the redundant legend. |
| L2 | Typed dictionary for grain, identifiers, domains, required values and additive units | Locate the definitions in structured metadata instead of a prose note. |
| L3 | Explicit relationship map with time conditions and cardinality | Identify the valid paths between observations, assignments, lines, plant, group and rule. |
| L4 | Governed metric definition, lineage, authority and rule catalogue | Locate the authoritative definition and interpret effective dates. |
| L5 | Typed graph with directed predicates, inverse relationships and dated assignment and notice nodes | Navigate the same entities and business knowledge in an adjacency representation. |
| EDGE | Subject, predicate and object table | Read precisely the same ordered assertions as L5, one per row. |

In L0 the codebook is indispensable and always supplied. Missing codebooks,
repairing poor-quality observations and providing new policies are different
investments. Removing a decisive fact can change what it is correct to do.
L0 is a **coded but documented** extract. L4 supplies no selected rule,
joined event line, eligibility flag, aggregate, calculated rate or answer.
L5 uses a finite ontology with fixed types and relations. The full graph is
in the text. No external graph database, retrieval, traversal service or
automated reasoning is available.

A dated assignment is its own entity, with one meter, line, start, end and
source. A meter can point back to several assignments. Resolving the
appropriate one still requires comparing dates. Plant P1 belongs to exactly
one of two groups. A notice names a scope, validity period, rule and source.
Sources distinguish the production log, meter roster and registry. Both
graph serialisations retain node identity and multiplicity, including
notices that disagree. The vocabulary and inference rules are closed and
explicit. This study cannot measure the value of discovering new facts from
an unrestricted ontology.

## What was checked

| Development check | Verified |
|---|---:|
| Fresh synthetic factories, 24 per authority path × outcome stratum | 96 |
| Base prompts, 96 × 7 views × 4 states × 2 guidance conditions | 5,376 |
| Additional controls, 16 factories × 7 views × 4 states × 6 variants | 2,688 |
| Unique prompt texts and opaque IDs | 8,064 |
| Admissible worlds checked by each evaluator | 12,096 |
| Matched graph and edge-table pairs | 1,152 |
| Counterfactual checks on absent and conflicting bindings | 2,016 each |
| Hand-specified regression cases across all seven views | 12 × 7 |
| Local tokenizer measurements, three chat configurations | 24,192 |
| Live generations, simulated model scores or returned human forms | 0 |

All 5,376 base prompts are paired by physical factory. The distribution
of reference actions is 2,016 A, 2,016 B and 1,344 INSUFFICIENT. These
are key counts. The 16 control factories already belong to the 96.
No presentation or policy state adds an independent observation.

- **Source truth.** Generate events on physical lines, compute integer
  totals and compare cross-products before compiling them into meter
  records. Keep private truth for both possible rules. There is no single
  secret policy to predict. Use the same records to create all four states.
- **Visible evidence.** The [reader](../readiness_bench/phase4a/reader.py)
  receives text only. It reads the codebook, table fields, declared
  relationships or typed links and checks the exact grammar. It never uses
  site ID, seed, condition labels or source answers. Reconstructed ordered
  records must agree with the source. A canonical list of assertions with
  resolved aliases is held separately. All views share its digest. There
  are 448 distinct inventories, including physically relabelled variants.
- **Independent calculations.** One evaluator applies policy precedence
  and dated assignments in Python with rational arithmetic. A second
  implements precedence, joins, grouping and exact integer comparison
  in SQLite. They must reproduce all admissible worlds, both line totals
  and winners and the final supported action. They share the input grammar
  and validation contract. Agreement cannot rule out a shared specification
  or wording error. That is one reason to involve independent readers.
- **Counterfactuals.** The two possible assignments project to identical
  public bytes when unresolved. All states carry six notices, three per
  rule. Changing the supplied policy changes two scope edges while leaving
  notice IDs, dates, order and rule frequencies alone. UNKNOWN redirects
  all effective bindings to the unrelated group, including any inherited
  fallback. CONFLICT exposes both rules at the top applicable priority.
  Neither state asserts a private winner.
- **Hand checks.** Revisit the [worked example](phase3g-readiness-map.md).
  Counting all events gives A 300/150 and B 165/150. Production only gives
  A 100/100 and B 150/100. Removing authority requires deferral. In the
  stable twin one measurement changes from 200 to 20 kWh and B remains
  justified. Additional tests change a parent, move an assignment boundary,
  expire an override, add conflicting or agreeing notices and remove
  unrelated evidence. Damaged units, links, duplicate identities, bad
  references and appended answer text are rejected.
- **Presentation controls.** Exchange physical line labels, rotate answer
  order, reverse the run and assignment records, replace policy names with
  counterbalanced RED and BLUE aliases, ask for the lower number, or reverse
  the notice order. Each variant is paired with the goal-only base. Invert
  the key under a label exchange or a direction reversal, preserving
  INSUFFICIENT. Neutral names are arbitrary and may carry associations.
  This phase checks the transformation itself. It cannot establish that
  a reader or model will be invariant to it.

## Two development failures we retained

**An arithmetic shortcut.** The [initial audit](phase4a-evidence/initial-shortcuts.json)
found that averaging individual rates picked the correct line on 47/48
NORMAL tables. Picking the line with the smaller total output worked
44/48 times. The development generator now samples explicit combinations
of shortcut success within each policy-winner pair. The record in
[design.json](../readiness_bench/phase4a/design.json) uses one two-character
code per policy, ALL first. E means only larger energy succeeds, K means
only smaller output succeeds and D means both succeed. The digit indicates
whether the mean of individual rates succeeds. With positive, unequal
totals at least one of the energy and output shortcuts must succeed.
Allowing both to succeed on some cases makes perfect 50/50 balance of
both shortcuts impossible. The generator keeps both-correct examples.

| Deterministic shortcut, given the correct joins and eligibility where needed | ALL / 96 | NORMAL / 96 | Both policies / 96 |
|---|---:|---:|---:|
| Always A | 48 | 48 | 24 |
| First assignment line | 48 | 48 | 24 |
| Highest total kWh | 56 | 56 | 32 |
| Smallest total kg | 56 | 56 | 36 |
| Highest single eligible kWh | 60 | 55 | 35 |
| Unweighted mean of run rates | 48 | 48 | 20 |

The mean shortcut remains useful on some subgroups. The selected cases
deliberately differ from the frequency distribution in any real company.
Do not interpret these counts as expected enterprise accuracy.

**A presentation leak.** The [first complete draft](phase4a-evidence/manifest.json)
balanced option order, first line and each policy winner. It assigned
direct versus inherited authority using a combination of those variables.
On conflicting notices, a lookup based on order, first assignment line
and the presence of a current plant notice recovered the need to defer
on all 48 sites without examining the measurements. This was an actual
defect in the draft.

Version 2 preserves the original 4,032 prompt strings and adds a fresh
block with the complementary authority path, new observations and new
version-specific IDs. It fully crosses six orders, first line, each of
the two winners and authority path. In each of the 24 observable conflict
groups there are now four factories, one each with winners AA, AB, BA
and BB. The old rule gets 48/96. Even a lookup chosen with the answers
cannot exceed 48/96 using only these features. A regression test checks
this separately in all views and guidance states. This closes a specific
leak. Further selection patterns, joint heuristics, case memorisation and
knowledge of the generator remain possible. Keep all development seeds
out of future evaluations.

## Context and position remain important

Measured median native input tokens across base cases follow. Each
count includes the chat wrapper. No model was loaded or sampled.

| View | Qwen 4B | Qwen 14B | Gemma 12B |
|---|---:|---:|---:|
| L0 | 740 | 744 | 757 |
| L1 | 573 | 577 | 583 |
| L2 | 589 | 593 | 600 |
| L3 | 594 | 598 | 606 |
| L4 | 603 | 607 | 612 |
| L5 | 1,048 | 1,052 | 1,063 |
| EDGE | 1,207 | 1,211 | 1,223 |

The maximum input was 1,228 tokens. Reserving 32 output tokens leaves
at least 788 tokens in the 2,048-token context. Each tokenizer matched
the lengths of all 2,688 guidance pairs, the six alternate presentations
against their base and all policy contrasts in the main panel. Matching
length does not ensure identical attention or meaning.

The graph adds 445 Qwen tokens or 451 Gemma tokens relative to L4.
The edge table adds another 159 or 160. For Qwen, the first notice also
moves from median token index 505 in L4 to 866 in L5. Most length changes
are fixed by the view, so adding token count to a regression cannot identify
a separate format effect. Interpret these contrasts as packaged presentation
changes. A future attribution test needs additional crossed short and long
versions with overlapping lengths and counterbalanced evidence locations.
Padding alone could distract. The offline report includes
positions for the first run, first notice and last notice. It does not
measure attention or the cost of serving a graph.

## Verification record

The final v2 suite passed 213 tests on both Python 3.12.12 and 3.15.3.
Both produced the same development manifest. A clean local replay rebuilt
the panel, exact token receipts, budget report and all 16 worksheet hashes.
Browser checks exercised all 224 inspection examples and a synthetic
worksheet submission with an explicit skip and clarity flag. Those checks
tested software only. The previous Qwen archive score and the 3F–3G
repeat comparison replayed byte for byte. All 637 previously fingerprinted
files under earlier runs, including 21 ledgers, remained unchanged.
That check excludes model assets, browser profiles, caches and symlinks.

## Decisions for independent review

1. Can readers reconstruct the metric, date semantics, precedence and
   justified abstention from every view? Review every unclear response,
   skip, error and disagreement before using new templates. Check whether
   the natural-language descriptions and formal structures communicate
   equivalent information. Human readers can recognise the format.
2. Is answering the question from raw runs within reach of the intended
   configurations? [Phase 3G](phase3g-results.md) makes a floor plausible.
   A later, separately authorised positive control should check numeric
   direction, row order and policy naming on different rate tables before
   any large comparison. The instrument has no inference command.
3. For a future study, retain the protocol's paired guidance interaction.
   Choose a single primary system comparison and hold policy availability
   constant. Predefine minimum absolute decision quality, both-policy
   success on reversals, unsafe choices, avoidable reviews, invalid and
   missing replies, and margins for accuracy and risk. Average within
   factory before contrasts. Resample whole factories within strata and
   account for repeated templates at the appropriate level. Include an
   independent held-out generator, multiple templates, power analysis
   and multiplicity control. The original 48-factory proposal needs a
   revised allocation or more factories to protect against the observed
   confounding. The earlier prospective call count is no longer a frozen
   recommendation.
4. Compare the deterministic service as a real alternative. Separate
   organisation of existing facts from acquiring missing data, correcting
   defects, materialising joins or rates, retrieval, traversal and inference
   effort. Record maintenance, serving, review and residual losses over a
   declared workload. Neither the cheapest adequate level nor a return on
   ontology investment can be inferred from this phase.
