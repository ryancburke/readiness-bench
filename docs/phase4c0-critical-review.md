# Phase 4C.0 review · How to test the value of preparation without selecting the winners

**Keep the proposed 1,344-call comparison on hold. Stop screening for a winner.** The 4B and 9B configurations both failed the agreed rule. Keep those results intact. For a separate exploratory study, fix the model list in advance and measure how preparation affects every configuration, including those that struggled. Reserve qualification for deciding which workflows warrant a substitution claim.

This is a retrospective review of `6f73184`. The [plan](phase4c0-plan.md), [observations](phase4c0-results.md), [original protocol](../PROTOCOL.md) and [conditional proposal](phase4c-proposal.md) stand. I replayed archived replies and inspected the exposed development design. No new model calls, human responses, pilot selections or changes to the protocol are part of this review. [Reproducible calculations](phase4c0-review.json) accompany it.

## 1. Selection can change the answer even with matched inputs

I tested a tempting rule on the earlier [Phase 3F recordings](phase3f-live-results.md). Start with all 48 factories under both supplied policies. Keep a factory–policy case only when **all three** systems correctly compared the two official rates. Now compare their decisions on a **different prompt**, which gave them eligible totals to divide. The filter uses the same cases for all systems. It never consults their totals answers.

| Cases used to score the totals prompt | ALL / NORMAL | Factories with both policies | Qwen 4B | Qwen 14B | Gemma 12B |
|---|---:|---:|---:|---:|---:|
| Original panel | 48 / 48 | 48 | 53/96 | 53/96 | 50/96 |
| All three passed the rate comparison | 13 / 1 | 1 | 8/14 | 13/14 | 9/14 |
| Remaining cases | 35 / 47 | 35 | 45/82 | 40/82 | 41/82 |

The two Qwens tied overall on the totals prompt. On the retained cases 14B led by **35.7 percentage points**. On the excluded cases 4B led by 6.1 points. Only one of 13 retained factories kept both policies. The apparent effect of guidance also changes. On the separate two-column prompts, 4B went from 45 to 44 correct overall when given steps, and from 7 to 10 on the selected cases.

This deliberately biased analysis illustrates a risk. It does not estimate bias in 4C.0, which kept every call, and 9B was never in Phase 3F. The counts above are case counts. The filtered rows lack the original paired factory design. Selecting models on a separate screening sample can support a question about **qualifiers** if declared before selection. It changes the population and cannot answer the general question about capability. Replacing failed models repeatedly also gives the eventual selection more opportunities to pass by chance.

## 2. What the business wording actually tests

| Phase 4C.0 business request | 4B correct | 9B correct | 4B correct in both row orders | 9B correct in both row orders |
|---|---:|---:|---:|---:|
| Higher | 13/16 | 5/16 | 6/8 | 1/8 |
| Lower | 15/16 | 16/16 | 7/8 | 8/8 |
| Both directions and orders | | | **5/8** | **1/8** |

The frozen threshold is seven complete tables per system. For the actual energy decision, the first row deserves particular attention. All 288 goal-only energy states in each matched Phase 4A.4 view ask for **higher**. The 21/32 headline for 9B combines 5/16 in the relevant direction with a perfect diagnostic in the opposite direction. These are short supplied-rate controls. They cannot forecast performance on the longer tasks. Even the sign of the observed 9B minus 4B difference depends on direction, from −50 points for higher to +6.25 for lower.

**The original energy question is answerable.** Higher kWh per kg means greater intensity. It says nothing about which line is preferable. On tables 2 and 6 the higher line switches, yet 9B chose the smaller rate in both row orders on both tables. On the full panel it never solved both higher requests in an opposite-winner pair. A general preference for a single letter cannot explain the pattern. Letter, row and option effects can still interact. Each numeric table has one option order, and the gap is linked to that order.

**The generic wording bundles several changes.** It removes the production domain, eligibility and ratio definition, renames the entities and column, and explicitly directs attention to displayed values. Equal token counts and positions within model help. They cannot separate the effects of those edits. Both configurations reached 32/32, so the difference in gains equals the original accuracy gap mechanically. A deterministic control sorting the fixed-width strings gets all 64 unique prompts right without parsing a number. This is a property of the task. We do not know which strategy either model used.

**Wording proposal for independent review.** Retain the original business request. For the second version change only the question, preserve the time qualifier when present, and keep the evidence, units, metric definition, authority, uncertainty policy, response contract and guidance identical. For example, “For which production line is official energy intensity (total eligible kWh divided by total eligible kg) numerically greater?” Avoid adding a calculation procedure, the word “worse”, or advice to disregard efficiency. Do not select the version that improves the score.

For allocation, “maximise expected net benefit” can suggest estimating probabilities of unknown coverage. The policy instead specifies an action across admissible cases, including NONE and REVIEW. Ask readers whether a paraphrase preserves those actions and the positive-tie convention. Blind readers to model outcomes and keys, rotate versions across readers, and have them independently state the target, units, applicable authority and when to defer. Resolve any meaning or key dispute before generation. If a revision is needed, version it and repeat human review. Keep disagreements visible. Score both accepted phrasings separately. A reversal between them limits the claim.

## 3. Decision decomposition should diagnose failures without filtering them out

The historical data show why passing a simpler prompt can mislead. Phase 3F tested policy-column lookup and official-rate comparison separately. A third prompt required choosing the line from two candidate columns under a supplied policy.

| Model | Both separate prompts right /96 | Both right yet combined wrong | At least one separate miss yet combined right |
|---|---:|---:|---:|
| Qwen 4B | 41 | 15 | 19 |
| Qwen 14B | 21 | 5 | 33 |
| Gemma 12B | 90 | 26 | 1 |

The prompts differ in orientation, information and response meaning. Neither result reveals the internal reasoning on another prompt. Keep all scheduled decisions in the denominator, including malformed, interrupted and missing replies. Preserve the final action as the business outcome.

| Separate measurement on matched cases | Energy intensity | Investigation allocation |
|---|---|---|
| Direct action, no intermediate help | A, B or INSUFFICIENT | A, B, NONE or REVIEW |
| Evidence and authority | Dated assignments, applicable policy and certified basis | Eligible sites, current contract paths and installations |
| Calculation and uncertainty | Eligible kWh and kg per line in each admissible case, compare before rounding | Deduplicated assets, recoverable energy and net benefit per site in each case |
| Choice given verified figures | Select the required direction or defer when winners differ | Select the best eligible positive investment or apply the tie and disagreement rules |

Run diagnostics in independent contexts on an outcome-blind, predeclared set, including correct and incorrect direct decisions. Compare reported intermediates with independent references. Score the action implied by those reported values with a deterministic rule. Never feed an answer key into the direct task. A separate verified-input condition supplies more upstream work and can make a choice nearly trivial. A service that actually performs that work is a separate workflow with its own cost. Do not claim a causal account of internal model errors from differences across prompts.

Half of the 48 development factories have the same winning line across all four supplied states. Ignoring the policy can look successful there. Of 384 allocation states, 96 have a single admissible world with two eligible positive options. Other states still test coverage, nonpositive value and uncertainty, sometimes requiring multiple comparisons. Report decisive changes and invariants separately and preserve both. The [previous shortcut review](phase4a4-critical-review.md) shows why even a correct allocation can conceal a valuation error.

## 4. What capability and readiness can mean here

**Configurations.** Keep Qwen3 4B as the historical baseline. The 9B configuration has a different architecture, training, native template, tokenizer and runtime. Its median short request was 340 ms versus 210 ms for 4B. Both used greedy decoding with two reported output tokens. Matching a cap does not match computation. Neither size nor this screen establishes intelligence. The retired 14B stays retired from the proposed primary comparison. Gemma remains a separate family check.

**Capability.** For a broader study, define the skill of interest before assigning any ranking. One approach is an independently authored battery of instruction following, quantitative reasoning and evidence integration in unrelated domains. Fix the tasks, weights, scoring and treatment of ties first. Use the same exact configurations, with no energy or allocation prompts, and publish failures alongside successes. Keep the ability scores separate from the inclusion rule. If the ordering is uncertain or changes by skill, retain the named comparisons and withhold the stronger-versus-weaker interpretation. If reasoning modes are introduced, report a fixed resource budget and an operational latency or cost comparison separately. Treat each mode as a configuration of its parent model.

**Readiness.** In all 288 energy and 384 allocation L2/L4 pairs I checked, the goal, record body, answer options, fact inventory, admissible worlds and expected action match. L2 already has a typed dictionary, relationship prose, ownership and detailed rules. L4 makes paths explicit, repeats the formula or value definition in a catalogue entry and changes the format label. The recorded 4B input difference is exactly +7 tokens for energy and +3 for allocation. The calculation does not cover 9B. A gain would support that specific presentation bundle. A null result would tell us little about the value of discovering previously undocumented facts, maintaining authoritative definitions or operating a graph.

L3 can separate the explicit links from the catalogue entry, subject to residual formatting changes. Compare L4 with L5 and L5 with equivalent edge rows to assess a graph presentation. Price actual retrieval, computed metrics, data repair and governance separately. L0–L5 are distinct interventions with potentially different costs and nonmonotone effects.

## 5. A route to the investment question

The failed screen answered whether this pair met a minimum entry standard. An exploratory study would ask how **each named system** responds to a change in preparation, including whether preparation makes it worse. The difference matters. Selecting only successful readers of prepared rates would exclude exactly the systems whose last step may limit the value of upstream work. Keep the screening outcome beside every result.

For each business wording and task, let the four matched success rates be a = 4B/L2, b = 4B/L4, c = candidate/L2 and d = candidate/L4. Three different quantities answer different questions.

| Question | Paired quantity | Interpretation |
|---|---|---|
| Did preparation help? | b − a and d − c | Absolute gains or losses within each configuration |
| Did the candidate gain less? | (b − a) − (d − c) | A positive value is consistent with a smaller gain, including a possible floor effect |
| Could the candidate use less preparation? | c − b plus absolute quality, harm and cost checks | A specified replacement can only qualify if both workflows are adequate and the candidate meets its margins |

Two views can test that particular substitution. Establishing the least sufficient investment requires checking all relevant lower-cost alternatives, including L0 and L1. If simpler alternatives remain uncertain, report the cheapest option demonstrated to meet the standard and leave the minimum open.

### Decisions to freeze before collecting more data

1. **Close this screen as failed.** Keep the seven-table rule and hold the original pilot. No requalification runs. The next deliverable should be a written, independently reviewed amendment before any new inference. Preserve the [protocol primary](../PROTOCOL.md) on supplied-policy guidance at L0/L1. A fixed-guidance readiness study is a separate question.
2. **For development, fix a finite roster.** I recommend a descriptive study of all four local configurations already evaluated in this programme, including earlier failures as diagnostic comparators. Record every configuration's role and selection history. Check only technical viability before dispatch, including memory and native context with the full output reserve. If a configuration cannot run the full design, record that fact and stop for review. Keep the roster and long cases visible. This convenience set cannot represent the market. At the [previously proposed scale](phase4c-proposal.md), four models × two views × two business phrasings × (12 factories × 6 states + 12 portfolios × 8 states) would be 2,688 direct calls before probes. This is a planning cost only. No budget or run is approved.
3. **Freeze the design before outputs.** Fix cases by outcome-blind sampling within task and generator block. Preserve all states per unit and balance policy reversals, margins, target labels, answer positions and row orders independently of the rates. Cross the same cases with every configuration, wording and view. Predefine sampling weights, context checks, token and time budgets, stopping rules, treatment of failures and reporting. Never redraw based on performance. Exposed development cases cannot become confirmation data.
4. **Estimate preparation and substitution separately.** At fixed goal-only guidance show every model’s L2 and L4 scores and their paired difference, by task and wording. Keep the four supplied energy states separate from missing and conflicting cases. Keep all eight allocation states and distinguish valid NONE and REVIEW. Average states within each factory or portfolio first, then compare models on the same units. Report gains, losses and paired uncertainty by unit within block. A smaller preparation gain may reflect a floor or ceiling. Also compare candidate/L2 directly with reference/L4, including absolute quality, unsupported choices, ineligible investments, review volume, time and total cost. A poor reference cannot establish business adequacy.
5. **For confirmation, select independently.** Before seeing any new target outcomes, define a candidate population, a disjoint capability assessment and a fixed selection rule. Include independent tasks beyond energy and allocation, specify family, deployment and compute strata, and freeze exact snapshots and inference settings. Retain all nominated systems regardless of target performance. Use multiple families and capability levels including a separately nominated flagship for a broader claim. Pair fresh unseen templates, generators and business domains across systems. More factories improve precision for a fixed pair. They cannot create additional independent models.
6. **Require positive evidence of adequacy.** Obtain owner-approved error ceilings, severe-harm limits, noninferiority margins, review capacity and lifecycle costs before confirmation. Predeclare a reference workflow and how alternatives will be compared if searching several levels. Compare against deterministic and manual alternatives. Count severe new harms per matched action before averaging. A cheaper workflow must meet absolute standards and paired margins with uncertainty. The [twelve provisional requirements](phase4a4-analysis.md) concerned a different nominated pair. Even perfect simulated performance left eight unresolved. A small pilot cannot certify replacement. Report inconclusive whenever the necessary evidence is missing.

## Reproduce the review

Use Python 3.12+ from the repository root with the [existing Phase 4A.4 package](phase4a4-replay.md). A fresh checkout can recreate the frozen development package using the command in that guide. The [audit](../tests/phase4c0_review_audit.py) checks the original archive digests, rebuilds the Phase 3F and 4C.0 schedules in temporary storage and independently reads answers from visible text. The 4A.4 section reads only design and token evidence. No model or network is required.

~~~sh
python3 -B -m tests.phase4c0_review_audit runs/phase4a4/review | cmp - docs/phase4c0-review.json
~~~

A successful comparison is silent. The tables above are descriptive checks of existing records. No population inference or claim of investment savings follows.
