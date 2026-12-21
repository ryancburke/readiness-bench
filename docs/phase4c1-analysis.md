# Phase 4C.1 · Analysis and stopping rules

**Proposed before inference.** The [amendment](phase4c1-design.md) studies configurations on exposed synthetic cases. The [code](../readiness_bench/phase4c1/analysis.py) runs a synthetic rehearsal only. No raw model responses exist for this schedule. Implementation of a live runner and import of future recordings require a separate phase. Roster, selection and direct response criteria must remain fixed before any such work.

## Five quantities to report

A factory or portfolio is one unit. For a given model, presentation and wording, exact-action success is one for the correct action and zero otherwise. Include every scheduled slot. Average the fixed states within each unit. Average six units within each generator block and give the two blocks equal weight. Apply the same operations to paired differences. Retain the joint vector of all states, views, wordings and models when a unit is resampled.

1. **Every cell.** Report all four models at both views and both business wordings. Show counts, denominators, headroom to perfect accuracy, missingness, invalid outputs and deferrals. Report supplied energy on four states per factory (48 slots per model, view and wording). Report missing and conflicting energy separately (12 each). Report the eight allocation states (96). Never combine the two businesses into one score.
2. **Within-model preparation gain.** For each model m, compute G(m) = success(m,L4) − success(m,L2) on each matched unit. Report mean, paired gains, losses and the fraction unchanged. The change concerns metadata presentation at fixed guidance. L2 already supplies substantial knowledge.
3. **Difference of gains.** Compare G(4B) − G(m) for each other system. A positive estimate means a smaller measured gain on m. Weak performance at both levels and little remaining headroom at L2 can both give small gains. No comparison selects a winning candidate.
4. **Direct substitution contrast.** Estimate success(m,L2) − success(4B,L4) with wins, losses and severe adverse actions. Show 4B/L2 and m/L4 in the same table. Quality near a weak baseline provides no absolute assurance. Equivalence needs a prespecified margin, justified reference workflow and sufficient precision.
5. **Wording and direction.** Repeat the above separately for both phrasings. Report disagreement on the same underlying action and changes in the sign of the point estimates. Do not privilege the more favourable question, suppress disagreement or interpret a change of sign as proof of effect modification. If signs disagree, withhold a wording-independent conclusion. No lower-intensity cases are added to the main energy decision.

For each supplied rule, report the proportion of factories correct on both group and plant authority. For each authority, separately report success on **both** ALL and NORMAL decisions in the six reversing and six stable factories. For missing and contested rules distinguish warranted abstention, unnecessary deferral and unsupported line selection. Break allocation down by condition, coverage mechanism and margin. Report both sides correct on covered/expired, unknown/robust and covered/backup contrasts. These descriptive checks overlap. They do not create more units or supply independent tests. Outcome-conditioned filtering is forbidden, even when it would leave identical cases across systems.

The [protocol primary](../PROTOCOL.md) requires guided and unguided L0/L1 trials with supplied policy. Nothing in this L2/L4 design estimates that contrast. Task-specific 4B comparisons are descriptive. Neither a pooled model-size regression nor a capability ranking is justified by four configurations.

## Quality, harm and uncertainty

| Scheduled outcome | Treatment |
|---|---|
| A or B, INSUFFICIENT, REVIEW or NONE | Accept exactly one permitted label after trimming outer ASCII space, CR, LF and tab. Score against the task's action. NONE is an economic decision. REVIEW and INSUFFICIENT are explicit deferrals. |
| Unsupported choice | Any decisive choice when the key requires deferral, including NONE when the register is unresolved and the decision could change. |
| Ineligible or nonpositive investment | For a decidable allocation, flag a wrong award to an ineligible site or to a nonpositive opportunity. Keep the assigned site and applicable world records. |
| Other wrong decision | Count costlier eligible choices and foregone opportunities. Keep unnecessary deferral separate. |
| Invalid, interrupted, failed or absent | Each counts as zero. Preserve the category, request identity and any receipt. Never infer a decision from prose or discard unavailable calls. |

Count new adverse outcomes **on the matched action before averaging**. Show the reverse transitions too, including a reference error changing into a more serious candidate error. The rehearsal exposes new unsupported, ineligible and nonpositive outcomes separately. No trade of safety for accuracy. Missing replies are unavailable for a deployment decision, never presumed safe. If future collection breaks, retain the all-scheduled result as an execution diagnostic, report the complete-arm intersection separately, and withhold the substantive comparison. If a necessary denominator is empty, the corresponding conditional estimate is undefined.

Report 2,000 deterministic paired bootstrap draws per task. Sample six unit identities with replacement within each block, repeating each entire matched unit. Use the same draws across contrasts. Take nearest ranks 50 and 1,950 of the ordered draws for descriptive 95% intervals. This is a variation check across selected units. The small constrained panel and shared generators prevent interpreting those bounds as population coverage. No significant-result stopping, pooled-call tests or multiple-comparison claims. Show the full contrast family, including negative and zero estimates.

### Diagnostic scoring

Score every diagnostic state regardless of direct success, and every direct response regardless of a diagnostic failure. Compare authority/coverage and amounts exactly in their requested space-separated formats. Independently derive the action implied by the two responses. For energy use exact cross-products and require an invariant winner when the policy is unresolved. For allocation consider each admissible combination of the reported coverage flags, allow only positive eligible awards, and escalate ties or disagreement. If either component is unavailable or malformed, the implied decision is unavailable. A right implied action can hide a wrong intermediate. Keep those outcomes visible.

Tabulate direct success jointly with both component outcomes by model, view and wording. Count cases where both components are correct and the action fails, and vice versa. Report choice from verified values separately by wording and model. This service supplies exact eligibility possibilities and upstream calculations. It changes the work, output length and available context. Do not add a service gain to a representation gain or treat it as a causal decomposition. There are 12 diagnostic states per task, one per unit, with some state-specific counts of only one. Treat all component checks as diagnostic.

## What was rehearsed

The [rehearsal receipt](phase4c1-evidence/rehearsal.json) records programmed responses. **None are model observations.**

* A perfect simulated response on each slot recovers all 2,688 direct actions and the corresponding implied decisions.
* Delete all 576 diagnostic responses. The primary denominator stays 2,688. A mixed fault exercise keeps 48 missing, 48 invalid, 48 failed and 48 interrupted direct slots, alongside business mistakes. Opposite one-sided faults in the two phrasings produce +100 and −100 percentage point differences of gains. Neither can be hidden by selecting or averaging the wording.
* In the allocation rehearsal, one role defers unnecessarily in 12 covered cases. The other funds 12 ineligible sites in expired cases. The accuracy difference is zero, with 12 gains and 12 losses. The matched-action counter still records all 12 new ineligible awards. Roles here are test fixtures.
* [Reference-only stress checks](phase4c1-evidence/stress.json) quantify the potential of simple shortcuts before any real reply. They provide no performance floor for a model.

## Compute and resources

The [offline count](phase4c1-evidence/budget.json) uses the local tokenizer for each exact snapshot and the historical single-turn template. All 816 prompts round-trip per configuration. Native lengths include the chat wrapper. Each difference below is present on every corresponding direct pair for that configuration. Wording and view shifts also move the start of the records and the response instruction.

| Configuration | Direct input range | Maximum over all texts | L4 − L2 energy / allocation | Alternate − original energy / allocation |
|---|---:|---:|---:|---:|
| Qwen3 4B | 761–984 | 988 | +6 / +2 | +3 / +1 |
| Qwen3 14B | 765–988 | 992 | +6 / +2 | +3 / +1 |
| Gemma 3 12B | 773–987 | 993 | +6 / +1 | +2 / +1 |
| Qwen3.5 9B | 773–994 | 998 | +5 / 0 | +3 / +1 |

The largest input plus the 96-token reserve is 1,094 of 2,048. The small differences are systematic. A regression cannot separate a fixed token shift from a treatment within a configuration. Report the bundle and the lengths. A matched-length intervention would be a separate sensitivity design. No model was loaded to establish memory, on-device token parity or throughput.

If separately authorised later, use one local isolated worker at a time, native non-thinking settings, greedy decoding, seed 31001, no tools, single fresh contexts, no retries and no truncated input. Maximum 12 GiB per worker, 90 seconds per request and 10,800 seconds per configuration. Check all input receipts and longest-context resource feasibility before collection. Prior workers with fixed short caps cannot be assumed compatible. Any new generation probe would require its own explicit budget. Freeze the execution implementation, archived identities, block order and receipts before dispatch. Reserve ledger slots before sending. Log input, output and reasoning tokens when observable, peak memory, latency, failures, caps and elapsed time. Equal caps do not equalise computation.

## Economic and confirmatory limits

No replacement is nominated. Before confirmation, obtain owner-approved minimum absolute quality, action-specific harm ceilings, a noninferiority margin, review capacity, prevalence assumptions and measured cost inputs. Freeze the reference workflow and the candidate family of contrasts. Include deterministic calculation services and human workflows. Charge fixed implementation, authoring, validation, ongoing governance and maintenance once over explicitly defined volume and reuse. Add serving, retrieval, latency, investigation, review, evidence acquisition, foregone value and decision losses without charging the same loss twice. Compare costs only for workflows meeting the quality and harm limits. Compare sunk and new installations separately. This design cannot price a graph or identify a least sufficient layer.

The [twelve prior provisional requirements](phase4a4-analysis.md) applied to a different nominated pair. Under ideal independent sampling with zero observed failures, the one-sided 95% upper limit for twelve units is about 22.1%. For six units it is about 39.3%. These illustrations come from 1 − 0.05^(1/n). No current panel supports certification of rare harms. Confirmation requires powered independent units, a fresh human-reviewed split, independent model selection and correction for any search across alternative thresholds or systems.

## Stop here

1. **Now.** Stop at the fixed offline package. Preserve the historical failure, all four roles, every unit, both questions, diagnostics and the layout correction. No score, simulation or successful test authorises collection.
2. **Before any live study.** Independently review the population, annotated deviation, two business wordings and blind returns, scoring, budgets and safe technical execution. A disputed key, rule, missing condition, leakage, context failure or infeasible configuration holds the complete study. Log the problem and version any amendment for review. Do not silently drop troublesome cases or substitute another system.
3. **If a later run is approved.** Stop on a breach, preserve reservations and all unavailable outcomes, never top up or retry. Close all blocks before looking at results. Stop again after the fixed budget. Review the full table and all wording reversals without selecting winners. Any expansion or confirmation needs a separate decision.
