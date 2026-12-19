# Phase 3B · How much preparation can a stronger model replace?

**Draft for review. No Phase 3B inference has run.** The business decision
is whether spending more on a model can avoid some of the cost of
preparing data while preserving decision quality, coverage and safety.
The [research programme](research-programme.md) also allows for the
opposite result, where a stronger model benefits more from preparation.

## First decision before spending on another model

[Phase 3A.1](phase3a1-results.md) produced valid labels, but the selected
interface returned A on every shipping case. Before expanding, test whether
the response follows the physical alternative when the letters change.

1. Build six **new**, independently checked business cases with two A, two B
   and two genuinely ambiguous targets. Exchange every A/B entity label
   to create a matched partner for each. Keep values and row order fixed.
   Run the local configuration first, once per presentation, under the
   prespecified label-last instruction and 32-token allowance. No tools,
   retries or shared history. This proposed first check costs 12 calls.
2. Report format compliance, choices, paired physical consistency, accuracy
   and unsupported choices. For a decisive pair, count consistency only
   when both actions are A/B and the letter switches. A consistent choice
   can be wrong. Two abstentions cannot pass a decisive pair.
3. Proposed diagnostic triggers are any unavailable reply, a constant
   letter on the decisive cases or fewer than three physically consistent
   decisive pairs out of four. If triggered, document the failure and
   review the interface before expanding. Do not silently drop a weak
   model, try prompts until one wins or tune on the main cases. If needed,
   design a separate comparison of free generation and constrained choice
   with INSUFFICIENT available. Neither can replace an earlier score.

These are prospective engineering checks for discussion. Six cases cannot
validate a safety threshold. Keep the independent human review blind and
resolve any material discrepancies before freezing the main panel.

## Two configurations, one common interface

- **S** is the exact local 4-bit Qwen3-4B-Instruct-2507 configuration.
  **L** is a proposed larger instruction model from the same family with
  comparable quantisation and reasoning mode. Select and pin the comparator
  using hardware fit and a prespecified independent capability measure
  before seeing its benchmark responses. A size label alone cannot
  establish which model is more capable.
- Give L the frozen 60-call calibration once and the same 12-case check.
  Reuse S's existing calibration. Check the same last-32 arm on both
  models. If it fails on either, report that comparison as blocked for
  review. Do not give each model its own best-performing instructions.
- Hold user prompt bytes, evidence access, output contract, context
  allowance, trial count and tool policy fixed. Use native templates and
  record templated input lengths, generated tokens, latency, failures,
  hardware, precision and reported reasoning work. Use greedy generation
  where comparable. Equal visible token limits do not ensure equal compute.
- Obtain separate approval for any new weights or hosted inference.
  Later repeat with an independent family and a frontier configuration.
  The first pair can identify a difference between two configurations.
  A capability trend requires multiple pairs. Deployment location,
  openness and model capability are separate attributes.

## Matched readiness experiment

Use **24 fresh synthetic sites** for exploration. None come from the
earlier development sets, calibration or six-case check. Start with the
original energy-intensity decision and introduce dated meter-to-line
assignments. Each run has an ID, a batch type, production in kg and a
time. Meter records give kWh and the corresponding run ID. A separate
assignment specifies which line the meter serves at that time. A site
rule determines whether changeovers count. Vary assignments across runs
so that a fixed meter-to-line lookup can be wrong.

Keep every underlying fact and relationship available in the main panel.
Prepare four views from one canonical event set. For example, the same
March assignment of meter M7 to line B must be recoverable in every view.

| View | Presentation of the same evidence | Investment being explored |
|---|---|---|
| R0 | Coded ERP tables with a separate full codebook, join definitions, units and site notes | Documented source extracts |
| R1 | Descriptive column and status names in the same tables with equivalent mappings | Naming and inline documentation |
| R2 | A governed metric definition and typed relational mapping with explicit units, roles, keys and validity intervals | A semantic layer |
| R3 | The same assertions as typed graph edges with assignment IDs, dates and provenance | Explicit graph representation |

For R0 the codebook might define `MT_ID`, `LN_CD`, `V_FROM` and `V_TO`.
R2 could express one assignment as a typed relationship with a half-open
date interval. R3 could connect the same assignment node to meter M7,
line B and the same two dates. Keep dates, inclusivity, missingness and
the governing rule identical. No view may materialise eligibility,
pre-filter runs, compute totals or name a winner. Round-trip each view to
the same assertions and check a counterfactual change of assignment.

R3 tests graph representation in text. A deployed knowledge graph also
involves retrieval, traversal, governance and maintenance. Test these and
ontology inference separately. If an ontology adds a decisive inference,
give the comparator equivalent facts or classify it as added information.

Cross each view with **goal only** and **goal plus procedure**. Both
contain the metric definition. Only the latter states the sequence for
joining, filtering, aggregating and comparing. Keep response instructions
in the same position throughout. Count template tokens and test for input
overflow before dispatch. Include length-matched checks before attributing
differences specifically to representation.

## Proposed call budget

| Block | Design | Calls |
|---|---|---:|
| Interface | Existing S calibration reused, L calibration once | 60 |
| Physical label check | 6 new cases × 2 labelings × 2 models | 24 |
| Main supplied-policy panel | 24 sites × 4 views × 2 guidance levels × 2 models | 384 |
| Hidden-policy diagnostic | 24 sites × R0 and R2 × goal only × 2 models | 96 |
| Swapped-label diagnostic | Same 24 sites × R0 and R2 × supplied goal only × 2 models | 96 |
| **Maximum proposed new calls** | One trial per cell and no automatic retries | **660** |

The 576 main and diagnostic calls use **24 site clusters**. Keep the
same cases, row orders and shuffled schedule paired across models.
Reserve a completely unexposed set of sites and templates for confirmation.
The proposed ceiling excludes later family replications, new length
controls and any separate decoder or retrieval studies.

## What would answer the hypothesis?

Let `Y(m,r,g)` be the equally weighted percentage of scheduled site
decisions with the exact correct action for model m, view r and guidance g.
Invalid, missing and failed responses count as unsuccessful. Report their
rates separately, alongside success among valid replies, abstentions,
wrong choices and baseline headroom.

1. **Preparation benefit.** With the goal only, compute
   `P(m) = Y(m,R2,goal) − Y(m,R0,goal)`. The main new contrast is
   `P(S) − P(L)` in percentage points. A positive value means the
   smaller configuration gained more from the semantic layer. A negative
   value is compatible with complementarity. A floor or ceiling in either
   model can also compress gains.
2. **Actual substitution.** Compare `Y(L,R0,goal) − Y(S,R2,goal)`.
   Can L on documented source tables clear both a tolerated performance
   loss and absolute business requirements? A smaller preparation gain
   alone cannot answer this. Report R1 minus R0 and R3 minus R2 separately.
   Identify the least costly adequate view only when the evidence permits.
3. **Procedural guidance.** Retain the [original protocol](../PROTOCOL.md)
   comparison. For each model average steps minus goal over R0 and R1
   within site, then subtract L's gain from S's. Show R2 and R3 separately.
   The new join task changes difficulty, so keep earlier studies separate.
4. **Missing knowledge.** In the diagnostic remove the governing rule
   from every representation, including derived hints. Use 12 cases where
   both rules agree and 12 where the winner reverses. Score the common
   winner or INSUFFICIENT respectively. Report unsupported choices and
   unavailability separately and jointly. Check that the hidden assignment
   cannot be reconstructed from selection rules as in Phase 2C.

Balance labels, eligibility rules and gap sizes. Include constant-letter,
first-row, fixed-policy, wrong-join and simple numerical controls. Verify
all targets using independent SQL aggregation and exact arithmetic on the
rendered evidence. Audit for answer leakage and compare swapped actions
after undoing the permutation. Retain all scheduled outcomes if a model
collapses to one label and flag the resulting limit on interpretation.

Show paired gains, losses and site-level intervals using the
[analysis plan](statistical-analysis-plan.md). Report a finding as
inconclusive when uncertainty is large. The 24-site study can inform
sample-size planning. It cannot certify equivalence or low rates of rare
unsafe actions. Before confirmation, agree on accuracy, availability,
risk limits and non-inferiority margins with the decision owner, then
freeze independent tasks and multiplicity handling.

## The enterprise investment decision

For each feasible model and view, calculate the per-decision cost over
the same horizon and workflow volume.

    (build + maintenance) / decisions
    + model inference + tools + expected human review + residual error loss

Separate measurements from assumed prices and shared costs. Report the
break-even volume for L on R0 versus S on R2 where a positive one exists.
Test sensitivity to maintenance, model refresh, error severity and reuse
of a semantic layer across workflows. A synthetic experiment alone cannot
price an enterprise implementation. If no configuration meets the agreed
quality and risk requirements, report that outcome directly.

**Next review package.** A verified six-case worksheet with swapped
partners, one fully rendered sample site in all four views, a proposed
model pair and resource budget, and a frozen scoring plan. No additional
model, data download or inference is included in this design document.
