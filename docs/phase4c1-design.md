# Phase 4C.1 · A fixed comparison of four local configurations

**Offline amendment for independent review. No inference authorised.** The 4C.0 qualification failed. Qwen3 4B solved 5/8 business tables and Qwen3.5 9B solved 1/8. The requirement remains 7/8 for each and the earlier 1,344-call proposal remains on hold. We propose closing that screen without another attempt. The question here is how each already observed configuration responds to a specific change in data presentation, including cases where either configuration or presentation performs poorly.

[Lock before sampling](phase4c1-lock.md) · [First draw](phase4c1-evidence/draw.json) · [Row-order amendment](phase4c1-amendment.md) · [Analysis plan](phase4c1-analysis.md) · [Independent review and replay](phase4c1-replay.md) · [Decision record](phase4c1-evidence/decision.json)

## The decision for this review

Should the four existing systems enter a descriptive study even though the proposed primary pair failed qualification? I recommend including all four for that limited purpose, subject to independent review. This preserves the ability to measure failures at the final comparison step. It cannot certify any replacement. The [original protocol](../PROTOCOL.md) still specifies a separate supplied-policy guidance contrast at L0/L1. No flagship was chosen here.

| Task | Independent unit for analysis | States per unit | Unique direct prompts | Direct slots across four models |
|---|---:|---:|---:|---:|
| Energy intensity | 12 factories | 4 supplied, 1 missing, 1 conflicting | 288 | 1,152 |
| Investigation allocation | 12 portfolios | 8 including NONE and REVIEW | 384 | 1,536 |
| Total | 24 units across distinct tasks | | 672 | 2,688 |

Each state has two views and two business phrasings under goal-only guidance. Each of the 24 units also has one fixed diagnostic state with six prompts, adding 144 texts and 576 potential requests. **The complete proposal would require 3,264 requests. The current generation budget is zero.** These are 24 independent unit identities for grouping, with substantial shared generator structure. They do not constitute 3,264 independent observations. Neither task is a sample from the population of enterprises.

## 1. Keep the roster fixed

Take the union of all distinct local configurations in [4B](phase4b-results.md), [4B.1](phase4b1-results.md) and [4C.0](phase4c0-results.md). The [machine-readable plan](../readiness_bench/phase4c1/design.json) binds each exact revision and original run manifest, including worker identity, quantisation, runtime, native template history and stop IDs. The roster is a convenience sample assembled during development. Its past performance was known when this study was designed.

| Configuration | Business screen history, complete tables out of eight | Role in this amendment |
|---|---|---|
| Qwen3 4B Instruct 2507 | 7, 6, 5 | Historical baseline. No claim of stable reliability |
| Qwen3 14B, thinking off | 2, 3 | Retired from its old primary comparison. Diagnostic here |
| Gemma 3 12B Instruct | 6 | Cross-family transfer check |
| Qwen3.5 9B, thinking off | 1 | Failed challenger, retained for diagnosis |

Keep every scheduled system regardless of past or future score. Report past screens separately. Never promote the best outcome into a preregistered primary comparison. If technical checks fail, document the failing configuration and hold the full design. No model replacement, smaller convenient test set, alternate quantisation, manual retries or favourable prompt search.

## 2. Compare two business phrasings

| Task | Original | Alternate |
|---|---|---|
| Energy | Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)? | For which production line is official energy intensity (total eligible kWh divided by total eligible kg) numerically greater? |
| Allocation | Which facility should receive the single investigation slot to maximise expected net benefit? | To maximise expected net benefit, which facility should receive the single investigation slot? |

Keep all instructions after the first line identical within a wording pair. The existing incidental time prefix is removed throughout. The assignment still specifies the period or plan day. Preserve both versions regardless of outcome. Energy always requests higher intensity, even if a lower intensity is desirable. The alternative makes numerical direction more explicit. This could itself help. Allocation shifts emphasis to the objective. Blind readers should check whether either change also affects the understood decision or offers procedural advice. An arithmetic reader cannot establish semantic equivalence.

The business alternatives retain eligibility, metric definition, units, authority and deferral policy. Coverage uncertainty admits possible cases. We do not invent probabilities from the word “expected”. No generic prompt, changes to precision, or instructions to ignore efficiency enter the direct comparison.

Both views use the neutral marker `Records Table`. L2 includes a typed dictionary, plain relationship descriptions, ownership, rule text and the records needed to decide. L4 reorganises the relationship paths and metric definition as a catalogue entry. Records, option order, goals, rules, admissible cases and truth match exactly. The change bundles explicit joins, formula emphasis and presentation. It does not buy additional facts, execute a service, repair records or operate a live catalogue. A later L3 bridge could separate joins, and L5 versus EDGE could test graph presentation. Neither is included here.

## 3. Diagnose decisions without screening on success

For every unit select one diagnostic state by a separate hash assignment from the locked list. All six energy states occur twice. The allocation schedule covers every core state, including ambiguous and unprofitable opportunities. Retain the entire set even if a component is invalid or wrong.

| Independent request | Energy | Allocation | Texts per unit |
|---|---|---|---:|
| Authority or eligibility | Effective policy source and certified gross or net basis | Coverage of A and B, including unresolved coverage | 2, one per view |
| Quantities | Eligible kWh and kg per line for both possible rules | Signed net GBP for both sites before coverage | 2, one per view |
| Choice from verified figures | Applicable rates in every admissible case, shown to eight decimals | Possible coverage and precomputed net benefits | 2, one per wording |

All contexts are independent. The last two texts have no L2/L4 arm. They represent an upstream calculation service, where only the two phrasings vary. Verified inputs contain candidate figures and admissibility facts, never action labels or a worked solution. Displayed rates preserve the exact comparison. The [independent reader](../tests/phase4c1_independent.py) checks every displayed amount including those where a small error would leave the winner unchanged.

Compare the decision implied by each system's reported quantities and policy with the reference and the direct decision. A wrong reported gross or net basis can coexist with a right action. Report each component's exact match, separate from the implied action. This design cannot identify the model's internal reasoning or distinguish every joining error from a calculation error. A full record-link trace and a real executed service would need their own interventions.

## 4. Select once and account for every unit

The [earlier audit](phase4c0-critical-review.md) showed why outcome-based filtering matters. In Phase 3F, requiring all three systems to pass a separate comparison reduced 96 cases to 14 and changed a tie on totals into a 35.7 point apparent advantage for 14B. Only one factory kept both policies.

The [sampling code](../readiness_bench/phase4c1/sample.py) and quotas were committed at `8da1b13` **before** drawing the sample. Selection reads synthetic generator attributes only. Answer identities, policy reversals, margin bands and gross/net bases are construction strata. No observed model answer, score, generic-control performance, reviewer preference, diagnostic success, prompt length or latency determines eligibility. No screened subpopulation replaces the full analysis.

Each of the four generator blocks contains 24 units. The first feasible partition in hash order covers all 24 exactly once in four sets of six. The one predetermined column index was 3 counting from zero. The same index applies to all four blocks. Every unit occurs in exactly one possible column. With a uniform column, first-order inclusion would be one quarter. This is a fixed deterministic draw, with correlated membership and only four possible panels. Bootstrap intervals describe sensitivity within the chosen panel. They cannot establish design-based coverage over the original frame.

| Generator block | Selected identities | Balance within the six units |
|---|---|---|
| Dispatch factories | 6, 7, 15, 17, 20, 21 | 3 reversals, 3 stable, 3 gross, 3 net |
| Calendar factories | 25, 30, 31, 33, 39, 44 | 3 reversals, 3 stable, 3 gross, 3 net |
| Direct coverage portfolios | 1, 3, 18, 20, 22, 24 | 1 boundary, 2 small and 3 wide spreads |
| Family-mediated portfolios | 30, 32, 33, 40, 43, 46 | 1 boundary, 2 small and 3 wide spreads |

Every energy block also has three near and three wide gaps under each rule. Across both portfolio blocks the covered-case spreads in pounds are 1, 1, 30, 42, 47, 53, 266, 693, 1,363, 1,917, 2,085 and 3,537. Target position occurs four times in each slot per energy state and three times per allocation state. Only cyclic option orders are used. The marginal balance does not isolate a causal effect of answer position. All model arms share one shuffled schedule. A slot never becomes another observation because a model repeated the same factory.

**One disclosed deviation after the draw.** The original row assignment made the higher covered-case site appear first in 10 of 12 portfolios, including every direct-coverage portfolio. We preserved that assignment and documented [revision 1.1](phase4c1-amendment.md) in `ffd2c51` before rendering. Row reversal is now stratified by the synthetic high-site identity within each block. It changes the presentation at sites 1, 3, 20 and 24. No unit, state, diagnostic selection, model or answer changed. First-site accuracy is 6/12 on covered cases, with residual block counts of 2/6 and 4/6. This is a proposed correction, subject to review. The [audit](phase4c1-evidence/design.json) reports both layouts. Do not select among them using future responses.

### Structural stress checks

* Applying ALL even when NORMAL governs gets 36/48 supplied energy decisions right if the ALL calculation is exact. Only six factories reverse. Report joint success across both policies on these factories. Row reversal and labels can still interact. Reading the first Assignment line matches the higher line in 8/12 ALL cases and 6/12 NORMAL cases.
* Always deferring when a rule is missing or contested gets 12/24 energy actions right. Always escalating uncertain coverage gets 24/36 allocation actions right. Check the stable and ambiguous states separately.
* Taking the higher underlying net value without checking coverage chooses an ineligible site in 12/12 expired cases. In the covered and backup states the higher site wins every time. The primary panel has no positive tie, although the policy requires REVIEW on a positive tie. The reader exercise includes that boundary. The earlier [Phase 4A.4 validity concerns](phase4a4-critical-review.md) remain relevant.

These are computations on synthetic reference cases. No model performance is being reported.

## 5. Separate capability from performance on this panel

Use the [capability specification](../readiness_bench/phase4c1/capability.json) for planning. No independent battery has been authored or scored, so report four named configurations. There is no stronger-versus-weaker ordering. Have independent authors use unrelated tasks for instruction following, quantitative reasoning and evidence integration. Freeze the sampling frame, content, independent answer checks, scenario count, precision target and exact resource settings before those responses. Average variants within scenario and scenarios within skill. Give the three skills equal weight. Retain every system on ties, discordant skills or wide intervals and withhold the ranking.

A confirmatory test of capability would need prospectively nominated families and levels, a flagship, and independent templates, domains and units. More factory states cannot substitute for more independent model configurations. Reasoning modes are additional configurations of the same model. Keep inference budgets fixed for the controlled analysis and compare operational latency and cost separately.

## 6. Freeze the analysis and stop

The [analysis and stopping rules](phase4c1-analysis.md) specify paired comparisons, failure accounting, technical limits and cost requirements. The [review packet](phase4c1-replay.md) includes a private inspection page and four separate blinded forms. Review the proposed new population, both questions, residual layout cues and the 3,264-request scope. No previous failure has been reclassified. Human wording review and live technical checks are outstanding. Even a successful review cannot initiate an inference run.
