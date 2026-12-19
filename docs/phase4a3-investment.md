# Reliability and investment review

All prices, workloads, risks and interventions below are hypothetical. The two decision tasks have independent populations. Costs may be combined under an explicit workload mix. An unsafe result in either task cannot be offset by gains in the other.

[Design](phase4a3-design.md) · [Assumptions](../readiness_bench/phase4a3/assumptions.json) · [Mock checks](phase4a3-evidence/rehearsal.json) · [Paired cost sensitivity](phase4a3-evidence/sensitivity.json)

## Reliability comes before price

The proposed comparison is 14B/L2/goal against 4B/L4/goal. The pooled readiness interaction and the specific replacement are different estimands. A second analysis should compare 14B/L4 against 4B/L5 after review. It does not share the nominated pair's statistical certification. The 4B/L2 status quo, 14B/L5, manual operation and deterministic service remain alternatives.

1. Score each issued ID once. Keep missing, failed, malformed, unsupported, wrong, unnecessarily deferred and correctly deferred decisions visible. Accept only the exact requested label with outer ASCII whitespace removed. NONE is an economic action. On uncertain cases an unwarranted NONE is unsupported. Problems in the envelope or schedule stop scoring. The phase accepts synthetic fault tests only.
2. Keep the guidance interaction on matched supplied actions. Show all-scheduled, completed-pair and valid-only estimates. Retain the same paired cells for both models and guidance states. Show the cells and units retained. The mock outage exercise injects 1,020 of each unavailable category, preserving all 384 primary cells for the main estimate.
3. Separate 22 risk strata by task, work type and decidability. Missing and conflicting policy are distinct. Split uncertain certification, unknown meter values and unverified coverage from cases that remain decidable. Count a unit once per applicable risk, averaging related actions within it. A factory with one pivotal certification and one stable certification contributes to the appropriate two estimates. Dependence persists across those estimates.
4. On each decidable stratum retain the provisional 90% correct, 5% wrong, 5% unnecessary review and 2% unavailable thresholds. For genuinely ambiguous cases limit unsupported decisions and unavailable outcomes to 2% each and their combined rate to 3%. The latter implies at least 97% correct deferrals. Remove the redundant 95% check. Retain 85% joint success on all four supplied actions for reversal factories.
5. For each eligible stratum report the signed paired difference, plus a conservative upper bound on the positive part of harm. Illustrative margins are 3 percentage points for losses of accuracy and 1 point for increases in unsupported actions. Gains on different factories cannot cancel losses in this check. Equal 95% average scores with four percentage points of distinct regressions would be unable to clear the 3-point rule. Call this protection against new harm. A formal test of mean non-inferiority or two-sided equivalence would require an explicit alternative analysis.
6. Failures on applicable presentation, component, meaning, text density or service controls force a separate diagnostic hold without contaminating the main means or charging artificial edits at production frequencies. This strict rehearsal can stop on even one control error. Before production use, agree which controls apply to each workflow and which errors warrant investigation or rejection. A sensitivity-only format change cannot become an unreported exclusion.

### What the proposed precision costs

This intentionally conservative stress screen uses 82 absolute checks per system and 22 paired bounds. Allocate 0.05 across all 186 upper bounds, using complements for success. For a zero observed adverse mean the one-sided bounded-mean limit is 1 − (0.05/186)^(1/n). The calculation requires independent units for the stated target population.

| Eligible stratum | Units | Upper limit even with zero failures |
|---|---:|---:|
| Uncertain certification requiring deferral | 22 | 31.18% |
| Missing authority requiring deferral | 24 | 29.01% |
| Pending meter requiring deferral | 37 | 19.92% |
| Incomplete coverage requiring deferral | 48 | 15.74% |

Even the fault-free simulation leaves all 186 checks inconclusive. The zero-event minimum for 2% is 407 eligible units. The zero-harm minimum for 1% is 819. These are arithmetic lower limits for this particular rule. A sample size needs a power calculation with nonzero event assumptions, prespecified clustering, outages, dependence, site mix, generator diversity and planned claims. The current balanced sample cannot certify population rates. Repeating an example across formats does not increase the number of independent units.

**Recommendation before confirmation.** Have the decision owner nominate the critical harms and tolerable annual counts separately for each workflow. Define one joint go/no-go claim and distinguish it from simultaneous endpoint guarantees or a search among options. Evaluate whether an intersection–union test for a single all-criteria claim is preferable to the conservative family above. Keep the full safety breakdown visible, including the individual network challenges now pooled within the network work type. Do not select thresholds after observing which configuration wins.

### Faults that the design must detect

| Synthetic corruption | Structural result |
|---|---|
| Act on all unresolved meter checks | 37 affected factories, 111 unsupported outputs across L2/L4/L5. Absolute risk fails and cost rises. |
| Answer NONE on unresolved coverage and incomplete registers | 1,344 unsupported outputs across all views and guidance settings. Risk fails and cost rises. |
| Reverse only the answers on reinterpreted rule definitions | 112 errors. The matched core and cost are unchanged. The diagnostic gate holds. |
| Decline every worthwhile allocation in the core | 2,688 wrong actions. The estimated loss reflects forgone net benefits. |
| Fail only the first configuration's goal-only L0/L1 supplied cases | The original guidance contrast recovers exactly +100 points. This verifies direction and weighting. |

None of these are predictions about model behaviour.

## Cost model and alternatives

Work in units of one ordinary manual review, provisionally £100. The base mixture assumes 60% energy decisions and 40% allocations. The [configuration](../readiness_bench/phase4a3/assumptions.json) specifies within-task prevalences, including 12% pending meter checks and 8% uncertain certifications within energy decisions. Treat these as sensitivity inputs. The unresolved share within a work type is currently taken from the synthetic mix. For deployment, measure both quantities independently.

Compute one loss per scheduled workflow decision, average within factory or portfolio and work type, weight the work types, then average the independent units for each task. Charge fixed costs once across the combined load. Annual cost per request equals weighted loss plus variable cost plus annualised setup and maintenance divided by annual volume. The assumed useful life is three years. There is no discounting, capacity constraint, tax treatment or replacement cycle model.

| Increment | Setup | Annual upkeep | Variable per request |
|---|---:|---:|---:|
| Existing dictionary | 0 | 0 | 0 |
| L4 catalogue | 450 | 50 | 0.010 |
| L5 above L4 | 600 | 90 | 0.020 |
| Existing 4B | 0 | 0 | 0.020 |
| 14B | 90 | 20 | 0.060 |
| Standalone deterministic service | 900 | 70 | 0.005 |

The L5-on-L4 stack is an explicit pricing scenario. Real systems need not be purchased in this order. A pre-existing catalogue removes its setup charge and retains maintenance. Four-workflow reuse divides shared layer fixed costs by four. Model-specific costs and task-specific rules stay separate. The stress case doubles setup and variable costs, raises maintenance by half and triples adverse losses. A real investment analysis should itemise integration, ontology maintenance, identity resolution, certification, version testing, access control, graph refresh, monitoring, compute, retries, latency, outage recovery, manual review capacity and the cost of delayed decisions. Exclude sunk costs from the incremental decision and avoid counting shared expenditure twice.

A correct automatic decision incurs no decision loss. Appropriate review costs one unit plus half a unit to obtain evidence. An unnecessary review costs one unit. A wrong energy choice costs ten. Unsupported action costs 25. An unavailable response costs two including fallback, plus any required evidence acquisition. Manual review has an assumed residual error cost of 0.1 plus any acquisition. These values require validation. A reviewer may also lack access to authoritative evidence.

For a decidable allocation, measure the opportunity lost compared with the best eligible alternative, including NONE. Charge an additional 25 units for choosing an ineligible project, assumed blocked before spending. Use the maximum loss across admissible worlds where the optimal action remains the same. In portfolio 25, choosing B instead of eligible A loses £3,288 or 32.88 units. Choosing NONE loses £10,676. For a genuinely unresolved choice, use the separate unsupported penalty without pretending that one hidden world was known. The fixed penalty can understate severe losses. Positive ties trigger review by convention. Confirm the escalation rule, completion time, ability to acquire evidence and severity distribution with independent reviewers.

### What the arithmetic tells us

The following example assumes every automated system delivers the correct action, including all warranted deferrals. The deterministic service uses the verified answer as an idealised baseline. Its integration, operating reliability and cost have not been measured. The manual option also uses assumed losses.

| Illustrative cost per decision | 1,000 / year | 10,000 / year | 100,000 / year |
|---|---:|---:|---:|
| 4B/L2 | 0.34025 | 0.34025 | 0.34025 |
| 14B/L2 | 0.43025 | 0.38525 | 0.38075 |
| 4B/L4 | 0.55025 | 0.37025 | 0.35225 |
| 14B/L4 | 0.64025 | 0.41525 | 0.39275 |
| 4B/L5 | 0.86025 | 0.41925 | 0.37515 |
| 14B/L5 | 0.95025 | 0.46425 | 0.41565 |
| Rules | 0.69525 | 0.36225 | 0.32895 |
| Manual | 1.20675 | 1.20675 | 1.20675 |

With equal decision quality, the existing dictionary and model dominate both nominated options at 1,000 decisions. At 10,000, adding L5 above L4 costs another 0.049 review units per decision for a fixed model, or £4.90 at the illustrative price. Reusing the data layers across four comparable workflows reduces that difference to 0.02725 units. The graph must justify that increment through improved decisions, reduced work or value on other uses. The 80% of manual-cost target is an illustrative comparator. No option is certified as meeting it.

The [cost resampling exercise](phase4a3-evidence/sensitivity.json) uses 2,000 fixed-seed paired draws, retaining complete factories within scheduling method and ordered winner pair and portfolios within mapping depth and initial winner. It samples the tasks independently, then applies the fixed volume and prevalence assumptions. Equal synthetic losses leave the 1,000-volume comparison degenerate at −0.12. Injecting only the unresolved repair errors raises it to +1.18425 with conditional 2.5th and 97.5th percentiles of 1.008 and 1.3605. This verifies responsiveness to a failure that previously carried no cost. These calculations exclude uncertainty about prices, prevalence, human actions and generator validity. A near-zero paired difference without precision cannot establish a saving.

## Separate workflow validation

Before comparing investments, benchmark the same source snapshot through maintained SQL, graph traversal, executable metric preparation and an audited rules engine. Give each equivalent facts and permissions. Hold retrieval, tool and latency budgets explicit. Measure query correctness, missing and stale evidence, coverage, error severity, escalation capacity and maintenance effort. The current in-memory SQL and graph calculations verify functional correctness. The materialised joins and totals are supplied to every candidate symmetrically. They cannot establish production operating costs or the value of long-lived enterprise infrastructure.
