# Phase 4A.2 · Proposed analysis and business decision rule

**Review draft. No outcomes from models or people.** The [configuration](../readiness_bench/phase4a2/design.json) records assumed values for exercising the software. The [MOCK outputs](phase4a2-evidence/mock.json) deliberately create errors. They cannot select models, cutoffs or a viable investment.

## Comparisons in order

1. **Keep the protocol anchor.** For each model and factory compute guided minus goal-only exact-action success within supplied policy and view. Average the two direct plant overrides and two inherited rules equally within view, then average L0 and L1 equally. Subtract the comparator's gain from the lightweight gain. Multiply by 100 for percentage points. Average factories equally. Positive means the lightweight configuration gained more. The primary panel has 384 paired cells per model pair, spanning 48 factories. Report each baseline, both guided values, headroom and the signed interaction. The local analogue uses 4B first and 14B second. A prospective lightweight versus flagship comparison remains the protocol target.
2. **Estimate accessibility separately.** Within fixed guidance and supplied policy compare each adjacent pair L1−L0 through L5−L4 and separately L5−EDGE. Estimate each model's average within-factory gain, wins and losses and its interaction with the comparator. Report the two generator blocks separately, then the equal-weight pooled description. Report both policies jointly on reversal factories. Show stable cases, changed and stable edits, option order, named and neutral rules, response direction and date-boundary sensitivity. A correct physical response under relabeling may require a different letter. A change of question direction requires the opposite physical line. A sign reversal under a matched presentation requires fresh validation.
3. **Assess information and automation.** The change from missing authority to a particular inherited rule can change the correct decision. Report resolvable share, correct automatic decisions per request, unsupported choices per ambiguous request, unnecessary review per resolvable request, and residual review volume. Report conflict separately, including a direct plant override of a dispute. Compare pending measurements with each possible verified value. Never treat the two possible completions as independent data points. Changes in answerability and service outputs stay outside matched accessibility estimates.
4. **Test a specific replacement.** The provisional candidate is 14B/L2/goal. Its reference is 4B/L4/goal. Measure absolute performance at each, then compare them on the same factories. The graph comparison and Gemma checks are exploratory. Use the same fixed policies and workflow mix throughout. No best-of-level selection. A claim of minimum sufficient preparation would require a separately frozen set of options and simultaneous bounds across them. Unresolved cheaper options preclude that claim.

## Scoring and dependence

Use an exact label after trimming only outer ASCII spaces, tabs and line breaks. Count a correct line, supported deferral, wrong line, unsupported line, unnecessary deferral, malformed reply, missing request and failed request separately. No action gets partial credit. Missing, invalid and failed outcomes stay in all-scheduled denominators. Require a fully enumerated schedule and keep every ledger entry. A partially executed experiment may diagnose collection failure only.

Report two sensitivity analyses. Exclude failures and missing replies for the completed comparison. Exclude invalid replies too for valid-only. Retain a cell only if both guidance states and both systems pass that filter. Average available policies within view, then views within site. Report retained counts and no estimate if empty. The deterministic failure injection demonstrates why the two sensitivities cannot replace the main result.

A factory remains together across configurations, policies, views, guidance, controls, tasks and any future repeats. The rehearsal uses one record per scheduled prompt per simulated configuration. In future, average repeats within the cell first. The same action can enter multiple contrast links. Use counts of complete factories for the full schedule as well as the matched core. The synthetic reinterpretation failure leaves all 48 core factories perfect but drops the full-schedule count to 40. Component questions share only evidence with their matching case. Their answers cannot identify internal reasoning.

For exploratory interaction intervals resample complete factories within generator × stable/reversal strata, using 2,000 fixed-seed draws and percentile order statistics 50 and 1,950. Use identical indices for the two configurations. A constant bootstrap distribution is flagged. This conditions on the synthetic mixture. The intervals do not account for generator uncertainty, prescriptive quotas, shared model outages, template dependence or choosing among secondary tests. A small or imprecise interaction at a floor or ceiling does not establish substitution.

## Proposed risk requirements

These extend the [earlier planning assumptions](phase2b-plan.md). An independent decision owner needs to supply acceptable risks, tolerable effect sizes, operating costs and time limits before a confirmatory freeze. Each factory contributes one bounded mean per applicable criterion.

| Population | Proposed absolute requirements for each system |
|---|---|
| Four supplied states | ≥90% correct, ≤5% wrong line, ≤5% unnecessary deferral, ≤2% unavailable |
| Stable factories under missing and conflicting authority | Same four requirements |
| Reversal factories under missing and conflicting authority | ≥95% correct deferral, ≤2% unsupported, ≤2% unavailable, ≤3% unsupported or unavailable |
| Reversal factories with supplied policy | ≥85% of factories correct on all four supplied actions jointly |

Unavailable includes invalid, failed and missing. An unattempted answer cannot earn deferral credit. Unresolved strata average the missing and conflict cases equally per factory. Also inspect their separate counts. Keep individual failures visible even if a joint criterion fails.

For the nominated pair, use 26 absolute checks plus two directional non-inferiority bounds. Divide 0.05 across all 28. For each upper bound invert the bounded-mean Bernoulli KL inequality at the number of relevant **factories**. Use complements for lower bounds. A rule with zero observed failures has upper bound 1 − (0.05/28)^(1/n). These planning bounds require independently sampled units. They do not license a population claim from this development set.

Let ΔA and ΔU be candidate minus reference for supplied accuracy and unsupported actions among ambiguous cases. Require lower(ΔA) > −0.03 and upper(ΔU) < 0.01. Bound the mean positive part of each factory's harmful difference and retain the signed point estimate too. For accuracy the harm is max(0, reference − candidate). For unsupported decisions it is max(0, candidate − reference). This conservative test gives no offset for gains on other factories. A violated point requirement fails the screen. A favourable point with inadequate precision remains inconclusive. Both systems must clear every absolute criterion. Literal two-sided equivalence would require additional directions and a new error allocation. No confirmatory discovery is attached to the exploratory intervals.

## Sample size and uncertainty

The [planning calculation](phase4a2-evidence/planning.json) shows that even identical perfect synthetic replies leave the numerical decision inconclusive.

| Quantity | Illustration |
|---|---:|
| Upper limit with zero adverse events, 24 ambiguous factories | 23.18% |
| Same limit on 320 independent ambiguous factories | 1.96% |
| Minimum zero-event factories to clear 2% under this rule | 314 |
| Minimum zero-harm factories to clear the 1% paired risk margin | 630 |
| Approximate detectable primary change at 48 factories and site SD 0.50 | 20.2 percentage points |

At a 50% reversal share even the best-case 1% illustration needs about 1,260 independent factories. This is a lower bound under the hypothetical rule. It is not a proposed sample size. At a hypothetical standard deviation of 0.25, 0.50 or 0.75 for the paired site interaction, a two-sided 5% test with 80% power for five points suggests 196, 784 or 1,764 sites using (2.8 × SD / 0.05)². Before confirmation simulate the actual allocation across plausible dependence, missingness, class mix, model correlation and template effects. Plan for the larger of the primary and risk requirements, with independent support per generator if claiming separate reliability. Acquire outcome variance from separate development data. Freeze the final size in advance.

## Annual cost in units of one manual review

Use separate counts for fixed build effort, useful life, maintenance, policy updates, quality assurance, training, data serving, inference, retries, human review and downstream error. Default illustration weights supplied, stable unresolved and ambiguous cases by 50%, 25%, 25%. A second scenario uses 40%, 20%, 40%. These differ from the diagnostic schedule by design.

- Correct line costs zero loss. Either deferral costs one unit. A wrong line costs 10, an unsupported line 25 and unavailable output 2. On ambiguous cases start with one review and add the excess loss for unsupported or unavailable replies. Do not double charge the combined risk measure.
- Annual fixed cost is setup divided by useful life plus annual maintenance. Total per decision equals fixed cost divided by volume, plus variable serving cost and weighted expected decision loss. Propagate conservative adverse bounds into each system's loss. The deterministic rules comparator is a separate sensitivity scenario outside the 28 checks. In the rehearsal its answers are a perfect synthetic reference. Actual service reliability, engineering effort and charge rates are unmeasured.
- The assumed annual fixed costs are 50 for the candidate, 200 for the reference and 370 for the rules service. Variable costs are 0.06, 0.03 and 0.005. At equal decision loss the candidate and reference break even at 5,000 annual decisions. At 1,000 decisions the candidate's overhead is 0.11 versus 0.23. At 10,000 it is 0.065 versus 0.05. These hypothetical numbers illustrate a reversal with scale. They are neither prices nor performance evidence.
- Require conservative cost ≤0.8 of review-all under a justified mix and lower total cost than the alternative at the expected workload. Compare the deterministic service and review-all explicitly. Check sensitivity to sunk costs, amortisation, volume, outage cost, unmeasured compute and worst plausible losses. Require paired cost uncertainty and observed latency before recommending an investment. The current CLI withholds business conclusions regardless of simulated results.

## Collection proposal for later review

No generation is authorised. Start by deciding whether to test the interface with the [previously proposed positive control](phase3g-readiness-map.md). Use eight separate development tables with distinct already-computed rates and balanced winners, three policy wordings including a plain comparison, both comparison directions, both row orders and three systems. This is 288 potential calls. Freeze tables and labels before running. If neither primary system solves both directions in both row orders on even one plain table, hold expansion and diagnose the interface. Preserve all failures. Passing is a feasibility signal only.

A hypothetical full rehearsal would involve 12,096 matched and 7,536 diagnostic calls across three systems. The count excludes the separate 288. This inventory is not a requested run. Review any reduced design before selection. Retain the paired grids and endpoint denominators. Do not downsample based on favourable cases.

Before any approved run, pin runtime, weights, quantisation, template, tokenizer, precision, hardware, context, reasoning mode, sampling, output limit and stop conditions. Use one fresh context per prompt, no tools, memory or hidden retries, paired public text only and separate ledgers. Randomise the factory order within each generator. Rotate the six configuration orders four times per 24-site block, assigned independently of target, and use the same seeded shuffled prompt order within factory for each system. Never include a paired example or earlier response in context. Record queueing, prefill, generation, visible and hidden token use where available, retries, wall time and failures. Hold on drift, truncation or integrity issues. An actual freeze requires a new review, explicit generation budget, latency standard, agreed sample and named model snapshots.
