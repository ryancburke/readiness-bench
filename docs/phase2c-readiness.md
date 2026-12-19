# Phase 2C readiness and answerability specification · v1

The [design](../readiness_bench/experiment/phase2c-v1.json), the
[condition table](../readiness_bench/experiment/prompts.py), and the generated
manifest and evidence inventory define this finite experiment. A site has
eight complete events, two normal and two changeover runs for each of A and
B. The goal is the higher eligible energy intensity. Only a strictly
positive denominator and a strict winner under every interpretation are
in scope. A future tie-aware domain needs a new response contract.

## Independently variable dimensions

| Dimension | Present implementation | Limits or next intervention |
|---|---|---|
| Structural quality | Complete, unique measurements in a fixed row format | Hold constant here. Separate duplicate, missing, stale and mixed-unit events in a future, versioned experiment. |
| Semantic clarity | Opaque field and status codes, explicit keys or descriptive terms | Code meanings and physical units can be withheld independently. Descriptive and keyed views retain the same grain. |
| Relationship explicitness | Each row directly binds a line, run type and measurements | A join, effective-date relationship or multi-hop path requires additional entities. |
| Information completeness | Every visible observation is retained. Missing mappings expand the admissible worlds. | An absent label and an absent measurement have different consequences. |
| Business knowledge | Known metric and two exhaustive rules, plus supplied, hidden or conflicting local policy | A private assignment alone cannot justify a line choice. |
| Procedural guidance | Goal plus exact ratio definition, with or without filtering and calculation steps | The goal condition already provides substantial analytical knowledge. |
| Context relevance | No memo, irrelevant office memo, duplicate rule or conflicting notices | Length, attention and position remain possible explanations. |
| Knowledge representation | Coded CSV with key or descriptive CSV, same row and measurement order | Graphs, semantic layers and retrieval are separate future manipulations. |
| Computational assistance | No tools or model inference, only mock recording | Later measure matched compute, then change tools, retrieval and verification separately. |

These axes can interact. The cumulative path is a demonstration of bundles
on one task. It does not impose a maturity scale on enterprises.

## Atomic evidence and contracts

Each line of `private/inventory.jsonl` joins to a prompt by opaque ID.
The inventory is evaluator-only. It includes possible interpretations,
winners and audit information. Each inventory record can be reconstructed
from the prompt, apart from the explicitly separate private selection
sensitivity. The manifest maps every condition to its flags.

- **Events.** Row position identifies a run within one presentation. The
  four cell assertions are line, observed status symbol and the two
  observed quantities. Preserve the header and the units per kWh.
  Row order has no business meaning. Every row states a single run.
- **Mappings.** For coded columns, one of X17 and X42 means output in kg.
  The other means energy in kWh, or Wh in the stated conversion control.
  One of P and Q means normal and the other changeover. Mapping options
  apply globally within a site. Each missing mapping admits both bijections.
  A descriptive header and expanded statuses supply the same semantics
  directly. Both numeric column orders occur equally often.
- **Rules.** The site includes all runs or excludes changeovers. No other
  option is admissible. Preserve every policy assertion including duplicates.
  Two explicitly conflicting notices of equal authority leave both rules
  possible. This is a declared resolution model for this text only.
- **Decision.** For each remaining interpretation, sum eligible energy
  and output separately by line. Convert Wh to kWh before checking totals.
  Compare exact rational intensities. If all worlds give the same line,
  select it. Otherwise return INSUFFICIENT. A match with a secret winner
  on an unresolved case is an unsupported choice.
- **Probes.** A separate prompt asks which field is kg or which code means
  normal. Exact response sets are X17/X42/INSUFFICIENT and P/Q/INSUFFICIENT.
  Require the same mapping in every world. A decision can survive loss of
  a mapping even when that probe cannot be answered. These probes measure
  explicit lookup and warranted withholding. The frequency and magnitude
  probes are a separate analysis of statistical predictability.
- **Context.** Record the task, metric, guidance and irrelevant memo flag.
  The memo flag corresponds to the fixed blue archive room and reception
  badge statements. Neither affects eligibility. Guidance supplies an
  algorithm and no new observation, assignment or intermediate answer.

The six evidence states can coexist. A key attached to codes makes a
meaning present but harder to access. A descriptive name states it clearly.
Agreement across rules makes a decision inferable. An absent key leaves
the code meaning unavailable. Equal notices are contradictory. The office
memo is irrelevant. Status can also be irrelevant under an all-runs policy.
The reader records options, claims and inferred identifiers separately
so these distinctions can be checked without a single ordinal score.

## Exact mapping of panels

Each row below applies to all 24 sites. Every displayed condition is a
distinct prompt per site. The eight core cells cross coded or descriptive,
supplied or hidden, and goal or steps. Their names use these three words
in order. All core cells provide both mappings.

| Cumulative step | Condition | Change in evidence | Worlds per site |
|---|---|---|---:|
| R0 | opaque | Neither mapping nor local policy supplied | 8 |
| R1 | units | Numeric meanings and units supplied, status and policy unresolved | 4 |
| R2 | coded-hidden-goal | Full key, including status | 2 |
| R4 | coded-supplied-goal | Local policy supplied | 1 |
| R5 | coded-supplied-steps | Procedure added | 1 |

R0 is a constrained export, with readable line identifiers, known grain,
candidate meanings and a specified goal. R1 is the smallest meaningful
standardisation here. There are no broken records to repair. There is no
distinct R3 relationship intervention because line membership and the
business metric are already stated. Reserve R3 for a genuinely relational
task. Equivalent descriptive names remain a crossed layout control.

| Other conditions | Relationship to coded-supplied-goal |
|---|---|
| no-numbers | Withhold only the numeric mapping. Exchanging positive numerator and denominator reverses any strict winner. |
| no-status | Withhold only the status mapping. Include all ignores it. Excluding changeovers requires checking both possible subsets. |
| conflict | Replace the assigned rule with the unresolved pair of notices. Same decision support as withheld policy. |
| other-rule | Supply the other admissible policy. Stable sites keep the line and reversal sites switch. |
| repeat-rule, memo | Repeat one assertion or add irrelevant material. Removing it restores the baseline. |
| wh, reverse | Scale the energy field with its unit, or reverse row order. Require the same canonical facts after normalisation. |
| swap-lines | Relabel both physical lines. A and B exchange. Map back before estimating physical changes. |
| field-keyed, field-missing | Direct numeric mapping question with and without the key, policy supplied. |
| status-keyed, status-missing | Direct status mapping question with and without the key, policy supplied. |

The pilot supplies 23 conditions. The minimal panel uses only the four
supplied factorial cells. Expanded includes the eight factorial cells and
two more ladder cells. Controls contains the thirteen remaining conditions.
Full includes all of them. The 120-prompt ladder reuses 72 factorial
prompts. Request IDs bind text and version. Trial numbers distinguish
legitimate repetitions of identical prompts.

## Verification and limits

A [finite grammar reader](../readiness_bench/experiment/evidence.py) takes
only the rendered text, enumerates all consistent combinations and computes
exact fractions. Independently, the [source verifier](../readiness_bench/experiment/pilot.py)
derives counterfactual rows from the site and checks Python cross-products,
SQLite aggregation, actual cell values, assignments, totals and the decision
in every world. Projection tests change hidden meanings and their aliases
together, and independently flip the private rule. Text must remain byte
identical exactly when all changed facts are hidden.

This proof is conditional on the declared finite alternatives. Natural
language, ordinary-world priors and business practices can suggest other
interpretations. Restrict evaluators to prompt evidence. In particular,
the generator's selection logic is a powerful extra source of information.
See the [leakage audit](phase2c-results.md). A correct label cannot establish
the computation used, and a common unit scaling can preserve the winner
even if ignored. Independent human review remains essential.
