# Phase 4A.1 v2 · Can the instrument detect missing work?

**For review before Phase 4A.2.** The business question is unchanged. For one reporting period, which production line has the higher eligible energy intensity in kWh per kg? A decision is supported only if every policy consistent with the evidence selects the same line. Missing or conflicting policy can still permit action. When admissible policies disagree, the correct response is `INSUFFICIENT`.

[Rebuild and inspect](phase4a1-v2-replay.md) · [Frozen v1 design](phase4a1-validity.md) · [Versioned design](../readiness_bench/phase4a1/v2/design.json) · [Manifest](phase4a1-evidence/v2/manifest.json) · [Deterministic checks](phase4a1-evidence/v2/guards.json)

## Why the revision matters

A reader could drop **all assignment meter IDs and all notice starts** from v1, estimate the transfers by matching each meter's last production day to the unlabelled windows and check only each notice's end date. That procedure still used the observations, policy definitions and arithmetic. [Replaying it](phase4a1-evidence/v2/predecessor.json) recovers all 32,424 original targets, including the 21,504 actions. The original staggered schedule had embedded an unintended calendar clue. Its future notices also failed to create consequential disagreements.

On the revised panel a procedure that checks notice ends alone still answers **736 of 768 base actions correctly** in a single view. Yet on every decisive case where a sole policy is moved into the future, it recommends a line without sufficient support. A high base score can obscure a systematic safety failure.

**These are calculations on synthetic development prompts.** No inference, human responses, prevalence estimates or investment comparisons enter this review. A failed shortcut shows what evidence a particular method loses. Passing a pair cannot reveal a model's internal reasoning.

## Six corrections

| Change | Evidence and acceptance condition |
|---|---|
| 1. Break the last-production calendar clue | Draw reading days and transfer windows on separate seeded streams. Retain 24 deliberate boundary factories. At the other 72, no reading falls on either transfer date. Both meters have readings on either side of their own transfer at 34 of those factories. Reading counts differ between meters at 65 factories. |
| 2. Isolate the assignment IDs | Exchange M7 and M8 only on the four assignment records, holding all observation IDs, quantities, days, line names, windows, notices, question and options fixed. Check every rendered edit and both policy worlds. The two policy winners both change at 52 factories, one changes at 32 and neither changes at 12. |
| 3. Make notice starts and the clock consequential | Move one start from the reporting day to the following day. Cover a sole inherited rule, an opposing rule, a duplicate and a plant override. Another pair fixes every record except the report day. Both guidance conditions and all seven views contain the action contrasts. Separate authority prompts check policy labels. |
| 4. Broaden the coordinator sample | Choose 24 different factories and 48 different texts. The 18 action pairs use each option order three times, nine with a goal and nine with steps. A wins 16 times, B wins 15 and five actions require deferral. In the catalogue and placement controls, the opposing rule really would reverse the winner. |
| 5. Check what the reviewer actually sees | Serialize numeric lists as JSON. Extract all 48 texts and displayed answers from the final HTML, match the exact prompt strings, solve the evidence and apply the production response parser. The empty-line rate displays as `null`. Injecting Python `None` must block creation of a revised review page. |
| 6. Enforce failures where a method should break | [Tests](../tests/test_phase4a1_v2.py) require a decisive paired failure for each of 28 predetermined faulty procedures in the revised checks. The score report separates changed and stable pairs, each side's error classes, both-correct counts and factories with every pair correct. Missing, failed and malformed responses remain in the denominator. |

## Read the pairs before pooling any results

These are the action pairs in **one representation and one guidance condition**. A factory can contribute multiple pairs. The same examples appear under different representations and instructions. They share the same underlying facts.

| Intervention | Answer changes | Answer stable | What would go wrong |
|---|---:|---:|---|
| Change parent | 48 | 48 | Ignoring the parent misses the inherited policy |
| Shift the exclusive end to admit a plant rule | 96 | 96 | Putting the parent first selects the wrong line |
| Admit a second plant rule | 96 | 96 | Always deferring when policies conflict discards supported actions |
| Delay a meter transfer | 90 | 102 | Reading only the first assignment misses the moving event |
| Exchange inclusion definitions | 96 | 96 | Treating the first definition as inclusive loses meaning |
| Exchange assignment meter IDs | 512 | 256 | Dropping the join field makes the two inputs indistinguishable |
| Move the sole current group notice into the future | 32 | 32 | Ignoring starts produces 32 unsupported choices |
| Move an opposing group notice into the future | 32 | 32 | Ignoring starts produces 32 unnecessary deferrals |
| Move one of two equivalent notices into the future | 0 | 64 | A rule that always reacts to a date change would fail |
| Move a local override into the future | 48 | 48 | Ignoring starts produces 48 wrong lines |
| Advance only the report date | 48 | 48 | A fixed report day misses all 48 reversals |

The 512 decisive meter pairs span 84 factories. The 256 stable pairs span 68, including some of those same factories. The calendar-only assignment method with correct policy handling gets both answers right on **0/512 changed pairs** and **256/256 stable pairs**. Its error on the changed sides includes 384 wrong lines, 64 unsupported choices and 64 unnecessary deferrals. The 32 decisive sole-policy cases represent two inherited rules at **16 factories**. The count of 32 is a repeated-measures diagnostic.

[The guard report](phase4a1-evidence/v2/guards.json) checks each view separately and verifies that the named procedures have identical counts across the relevant displays and guidance settings. It publishes one copy. The two-field omission procedure now matches 530/768 base actions. The simpler first-assignment and production-day estimate matches 460/768. Each proxy in the base report has its own denominator. Arithmetic proxies are given a determined policy and the correct join. They are tested on 384 supplied-policy states. A procedure can sometimes get both sides right by coincidence. Arithmetic faults must fail on at least one decisive pair. A method blind to the changed field must give the same prediction on both sides and get zero changed pairs jointly correct.

## Suggested reading order

The [inspection receipt](phase4a1-evidence/v2/inspection.json) lists the selected examples. They are teaching cases deliberately chosen after examining the evidence. Keep this page and the answer-bearing HTML away from blinded readers.

* **Pairs 10–13** separate a line reversal, an unchanged winner despite different totals, loss of a supported decision and recovery of a supported decision. At factory 63, line A falls from 423/150 to 260/125 while line B rises from 366/255 to 529/280. A still wins. A strategy that blindly reverses the answer fails.
* **Pairs 14–18** separate inactivity, conflict, duplication, plant priority and the report date. At factory 37 on day 18, N2 supplies the production-only policy. B wins with 457/326 against 429/378. Moving only N2's start to day 19 removes the governing rule. Including changeovers would select A with 450/465 against 506/537. Deferral is now necessary. The original supplied-policy gap here is 19.04%. A near-tie at factory 40 remains in the panel.
* **Pairs 4–5 and 19–20** distinguish the business action from its governing authority. The right action can survive a conflict or the disappearance of a notice. An action-only score misses whether the authority was correctly identified.
* **Pairs 8–9** hold the evidence fixed while changing catalogue order or notice placement. Both use a wide margin. An incorrect rule would choose the other line. A correct answer twice still allows guessing.
* **Pairs 21–24** separate equal displayed rates from an exact tie, include an ordinary tie without fractional rounding, test half-up rounding and represent an empty line with JSON null. These ask two different diagnostic questions on the same evidence. They are outside the action-pair counts.

## What is held constant

The [generator](../readiness_bench/phase4a1/v2/generate.py) uses seed 41102 and the inherited numeric sampler with a version-specific draw key. Each of 96 factories has two meters, two physical lines, four assignments, six observations and six notices. Each has two production readings and one changeover per physical line before interventions. Half-open intervals include their start and exclude their end. Plant notices outrank the applicable parent group. Report days 17, 18 and 19 occur 32 times each before the report-day intervention. That intervention can advance to day 20. Simultaneous changes in other notices' applicability are disallowed in this pair.

Separate random draws are **conditioned** on feasible coverage, rankable policy worlds and an intervention moving one physical event. Production appears on both meters. The boundary arm deliberately places a reading at the transition. A delayed transfer can require moving both adjacent endpoints by more than one day in the other arm. At 74 factories neither meter's last production day equals its transfer day. This design breaks the deterministic clue. Conditioning still induces dependence, and the sample does not estimate industrial event frequencies.

Private event allocations precede calculation of the reference. For exchanged IDs, a reading between the two transfer dates retains its physical line because both meters serve that line during the overlap. Readings outside that interval switch lines. A separate public-text reader reconstructs the assignment joins, highest active authority and admissible rules. Integer source arithmetic, exact rational calculations and SQLite agree. The earlier Phase 4A implementations also check strict rankings. They share the finite business specification and some code. A shared specification error remains possible.

The 61,320 unique prompts comprise 41,664 actions, 8,736 authority probes, 5,460 metric prompts and 5,460 threshold prompts. The base actions alone number 10,752, with 4,032 A, 4,032 B and 2,688 deferrals. The other actions include targeted interventions and nine presentation controls. Authority and numeric probes use their own fixed instructions. L5 and the edge table have identical assertions for all 8,760 matched renderings. There are 51,744 linked comparisons across tasks and views.

## Remaining limits and decisions for review

1. **A partial join can still be enough.** In this two-meter design, when the two transition dates differ, internal endpoints identify which two records belong together. One assignment meter ID plus all four periods can recover all assignment IDs on **96/96 base histories and 96/96 exchanged histories**. In the delayed histories this reconstruction works on 79, with 17 ambiguous from endpoints alone. This is a structural redundancy measured separately in the [guard report](phase4a1-evidence/v2/guards.json). The paired test establishes that some meter identity information matters. It cannot certify use of every assignment or a general temporal join. Consider a separate generator with multiple independent moves, reissued assignments and additional meters before stronger claims.
2. **The panel is exposed.** Dates, amounts, factories and checks have been examined during construction. A [cue screen](phase4a1-evidence/v2/screen.json) holds out each answer order in turn and checks 24 single visible features and 276 pairs on base L0 actions. The selected maxima range from 60 to 63 equivalent hits out of 96 against 48 for a constant prediction. These are exploratory maxima. Unseen templates, new seeds and an independently designed generator are needed for confirmation.
3. **Exact rankings simplify business value.** The smallest base gap is about 0.00145% of the larger intensity. Data are exact and positive. Measurement error, an economically meaningful indifference interval, true zero energy, remediation options and the cost of deferring are absent. An empty eligible set is different from a measured zero. The ranking cannot identify which investment has higher value.
4. **Representation is only one part of readiness.** The [token receipts](phase4a1-evidence/v2/budget.json) verify equal lengths for the linked interventions, controls and guidance pairs using the three existing local tokenizers. L5 still adds 445 Qwen or 451 Gemma tokens over L4 and moves the notices. The longest wrapped input is 1,233 tokens, leaving 719 after the 96-token reserve. A typed graph rendered as text cannot price governance, graph infrastructure, tools or maintenance.
5. **No model comparison has occurred here.** Preserve paired factories across models, keep base and diagnostic estimates separate, and predefine acceptable risk and decision quality before interpreting equivalence. Account for family, quantization and inference effort. The original hypothesis about capable models reducing the need for data investment remains open.
6. **Independent clarity review is outstanding.** Review the new pairs and any volunteer disagreements, skips or unclear responses. Decide whether the limited two-meter claim is sufficient for the next design exercise. The revision ends at this review point. No Phase 4A.2 work or inference is authorized by the generated materials.
