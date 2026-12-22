# Phase 4A exit review · What would a correct answer establish?

**I recommend closing Phase 4A as development work and moving to the limited Phase 4B calibration once authorised.** The frozen keys and engineering checks stand. I would hold the large readiness comparison and any business recommendation. The strongest new concerns are a way to get installation decisions right without valuing the assets, a narrow subset of control cases and a reliability measure that can conceal new, costly mistakes.

This is a post hoc review of dc53b20 against the [precommitted stopping rule](phase4a4-stop.md). The [frozen instrument](phase4a4-review.md), response history, costs, thresholds and reference answers are unchanged. The additional calculations below are offline interventions and synthetic scorer tests. No model or volunteer has been evaluated here. The [full review data](phase4a4-evidence/critique.json) include changed fields, outcomes and hypothetical failures. The coordinator can open `private/inspect.html` in the [local review package](phase4a4-replay.md).

## How much weight can the 24 examples carry?

They show several real improvements. The two flawed procedures that previously got all 48 sides right now get 36/48 sides and both answers on only 14/24 pairs. The plant procedure fails on pairs 2, 4 and 12. The contract-count and margin procedure fails on 13, 15, 17, 18, 19, 23 and 24. They still do substantial arithmetic. These results test particular explanations for success. They do not predict model scores.

The packet has 48 distinct texts from 12 factories and 11 portfolios. Only 12 and 24 change format while holding the facts fixed. Of the 24 energy sides, 23 are L4. Of the 24 allocation sides, 23 are L5. Neither comparison involves L0, L1, L3 or EDGE. Only one energy side requires deferral. In allocation, A is right 12 times, B six, REVIEW four and NONE twice. The original core balances answer position. These selected examples cannot estimate a readiness effect or a typical business mix.

### Energy

| Pair | Reference | What the pair actually checks |
|---|---|---|
| 1 | A → B | Two ends of one membership boundary move together. A good test of inheritance. It gives no evidence about local priority. |
| 2 | B → A | Strongest local-rule case. Both groups say production only. Changing N6 alone makes the plant agree. Copying either group misses the left side. |
| 3 | A → A | The plant changes its policy, but the ranking survives. A correct action could conceal a wrong policy. Inspect authority separately. |
| 4 | A → A | Strong negative control. A live, unrelated group changes. The old procedure actually fails on the left. |
| 5 | A → A | Only the current parent changes. A system that never checks a parent can also pass. Pair with 1. |
| 6 | A → A | One changed rule turns parent disagreement into repeated opposition. Correctly preserves the override. Fixed scope depth still makes priority simple. |
| 7 | A → B | Gross is the minority. Moving its publication from day 14 to 20 changes the basis on day 19. |
| 8 | B → A | Net is the majority. Its publication crosses day 19, with five records present. This defeats always using the more frequent basis. |
| 9 | A → B | The two bases occur twice each. A useful frequency control. Pairs 7–9 all cross the same boundary, so they give little evidence about resolving more complex revision histories. |
| 10 | INSUFFICIENT → B | Both A and B are possible before approval. An automatic response to the pending flag passes this example. |
| 11 | B → B | Both admissible bases select B. This defeats blanket deferral. The factory changes between 10 and 11, limiting causal attribution across them. |
| 12 | B → B | A genuine L2/L4 comparison, but a single case. Both presentations supply the policy. The old plant shortcut is wrong twice. An unchanged answer alone can hide a consistent error. |

### Investment allocation

| Pair | Reference | Judgment |
|---|---|---|
| 13 | A → B | Direct route swap. One site loses eligibility at a £51 spread. Compact test of coverage. |
| 14 | A → A | Both retain coverage. A useful invariant, though ignoring every route works here. |
| 15 | A → B | Strongest evidence of a consequential family mapping. The losing site becomes ineligible, so the final side needs little ranking ability. |
| 16 | A → A | The exchanged paths both remain covered at a £38 spread. Helps detect sensitivity to irrelevant mapping changes. |
| 17 | REVIEW → A | Excellent test of uncertainty under a fixed rule. Weak evidence for the financial value of escalation at a £1 spread. |
| 18 | REVIEW → B | Same logical contrast with an incomplete register and a £1,963 spread. The assumption that a register knows it is incomplete deserves human scrutiny. |
| 19 | A → B | Expiring one installation changes the financial winner with coverage fixed. The site retaining the shared asset always wins this family of edits. |
| 20 | B → B | The other site's benefit drops by £4,186. The same shortcut passes. This tests that a value change need not force a new choice. |
| 21 | A → REVIEW | A status change alone can justify escalation. The case lacks any probability, delay or price for resolving uncertainty. |
| 22 | NONE → NONE | Both opportunities have negative value. No path is worth pursuing. Differences between 21 and 22 combine both downtime assumptions. |
| 23 | REVIEW → A | One downtime field changes, with the same £2,675 absolute spread. A strong test of which candidate's coverage matters. |
| 24 | A → A | Matched L4/L5 facts with a £1 gap and only A eligible. The old shortcut is wrong on both sides. A difference in model replies could reflect wording, length or grouping. |

## Additional checks on the highlighted examples

All edits were made on copies of public text. The relational and graph computations and the separate public reader agreed on all edited outcomes. The edits did not enter the schedule.

**15 · Does a family mapping really matter?** A's primary asset X2 has live routes through K1 and K3. At day 20, K1 reaches F4 while F1 via K3 has expired. Moving K1 to F5, whose contract ends on day 20, removes A's last qualifying route. B remains eligible. The values stay at £8,533 and £7,016. Extending only F1's contract restores a second path and makes A correct on both sides. This is convincing dependence on relationship identity. A relational join can recover exactly the same information. It gives no estimate of the additional return from operating a graph service.

**17 · Correct under policy, questionable as a financial prescription.** On the left B is safe at £7,044 and A could earn £7,045. Knowing A is eligible can add at most £1 over taking B immediately. The rehearsal charges £150 for review and evidence acquisition. Under those illustrative assumptions, a purely financial decision maker with permission to choose B could never recoup the fee in this case. Formal escalation may serve other policy goals.

| A downtime | A's benefit | Pending coverage on A | Pending coverage on B |
|---:|---:|---|---|
| £5,931 | £7,045 | REVIEW | A |
| £5,932 | £7,044 | REVIEW | REVIEW |
| £5,933 | £7,043 | B | REVIEW |

A £2 change reverses which uncertainty is pivotal. At equality the prescribed tie convention determines the action. Keep this as a boundary test. Do not equate exact compliance with economically optimal review.

**19 · The installation matters, but is the arithmetic necessary?** X3 contributes 9,400 recoverable kWh. At A's tariff the link is worth £2,820. When it ends, A falls from £12,924 to £10,104 and B stays at £11,386. On all **96/96** single-site removal states, a procedure can pick the site still linked to the shared asset while ignoring prices, forecasts, contracts and costs. This is a regularity in a particular intervention. The procedure has no unique choice on the original two-linked-site sides. It does not solve the full benchmark.

Changing X3's recovery rate from 80% to 40% on both sides makes A worth £11,514 then £10,104. B is now £10,070. The answer stays A after losing the link, by £34. For any future claim about valuation require this opposite pattern on fresh cases and check intermediate net values. The saved A → B key is correct.

**21–22 · Cross the costs separately.** I completed the eight combinations implied by the two site downtimes and the two contract states. The middle two rows are additional checks.

| A costs | B costs | Net A / B | A active | A pending |
|---|---|---|---|---|
| Ordinary | Ordinary | £13,906 / £11,821 | A | REVIEW |
| Ordinary | High | £13,906 / −£590 | A | REVIEW |
| High | Ordinary | −£363 / £11,821 | B | B |
| High | High | −£363 / −£590 | NONE | NONE |

These show that raising A's downtime makes its missing coverage harmless. B's own costs then decide between a safe investment and doing nothing. Under the same £150 illustration, perfect immediate information beats taking B in the first row only when the chance A qualifies exceeds £150/£2,085, about 7.19%. No such probability is supplied.

**23 · Check the actual threshold.** A is safe at £7,850. B is pending and worth £13,696 less its downtime. B's original downtime switches from £3,171 to £8,521. At £5,845, £5,846 and £5,847 the answers are REVIEW, REVIEW and A. The middle answer follows the positive-tie convention. Before the original change the maximum gain is £2,675, so the illustrative break-even probability is 5.61%. This supports testing compliance and the value of information separately.

## Stress test of the 12 requirements

The [frozen analysis](phase4a4-analysis.md) asks for one joint claim about 14B/L2 versus 4B/L4, at fixed goal-only guidance. The table covers six checks per task. The numerical results are **perfect mock responses**, with each unit counted once.

| Requirement | Limit | Energy units and upper bound | Allocation units and upper bound | Verdict |
|---|---:|---:|---:|---|
| Candidate failure on decidable work | 10% | 48 · 6.05% | 48 · 6.05% | Both clear |
| Reference failure on decidable work | 10% | 48 · 6.05% | 48 · 6.05% | Both clear |
| Positive increase in decidable loss | 3 pp | 48 · 6.05% | 48 · 6.05% | Both inconclusive |
| Candidate unit with failed deferral | 2% | 41 · 7.05% | 48 · 6.05% | Both inconclusive |
| Reference unit with failed deferral | 2% | 41 · 7.05% | 48 · 6.05% | Both inconclusive |
| Positive increase in failed deferrals | 1 pp | 41 · 7.05% | 48 · 6.05% | Both inconclusive |

**Precision.** Four clear, eight cannot clear at this sample size. Even a single failed deferral affects 2.44% of eligible energy units or 2.08% of portfolios. The unit-based deferral criterion gives each eligible factory between one and four opportunities to fail. Every portfolio has three. The 1% new harm criterion and 2% absolute criterion both require zero observed events here. The zero-event feasibility minima are 29, 99, 149 and 299 units for the four respective limits of 10%, 3%, 2% and 1%. A powered sample needs a realistic event model. These cases are selected development units, so these bounds cannot authorise deployment.

**Logic.** A one-sided 5% test per component is defensible for a single fixed claim requiring all twelve to pass, assuming each component test has valid sampling. It does not support selecting a model after seeing results or treating all intervals as simultaneous guarantees. The proposal still needs business agreement on severity, acceptable harm and case mix. The earlier 186 checks remain useful diagnostics.

**A counterexample that matters.** Begin with perfect mock records. On the 24 family-mediated portfolios only, make the candidate fund an ineligible site on every decisive mapping swap. Make the reference request unnecessary review on every stable mapping swap instead. Keep all other responses correct.

- Both fail on 24 of 960 decidable allocation cases, 2.5%. Each affected portfolio has one error on each system. After averaging, the paired measure reports **zero new harm**. All 504 common controls per role remain correct.
- Neither the 12 nor the 186 screens records a point failure. The joint result stays **inconclusive**. There is no false approval. Against a perfect reference the candidate's new decidable harm is 2.5 points and one detailed screen does flag the error.
- The decisive mapping comparison reveals the failure. The candidate solves both sides on 24/48 portfolios overall and 0/24 in the family block. Its assumed allocation loss is greater on every affected portfolio. The missed investments, ineligible commitments and unnecessary referrals are not economically interchangeable.

This is a limitation of the estimand. The positive part is taken after averaging within the unit. It measures the increase in that unit's overall error rate. It cannot count new harmful actions that were offset by gains on different actions. Before any reliability claim, report the frequency of newly ineligible commitments and missed deferrals on the same decisions, before unit averaging. Preserve the existing measures, show block-specific paired success and signed economic regret, and prespecify which safety events can rule out substitution.

**Diagnostic coverage.** The three views now match on 504 controls each. There are 216 energy and 288 allocation checks from only eight units per task. Selection takes every sixth unit, exactly the rule that produces a £1 base spread for the eight selected portfolios. The four direct portfolios in that subset all have B as the higher-value site before edits. Holding the counts equal fixes a fairness problem, but leaves wider spreads untested by these presentation and component controls. Wider spreads do occur in the scored actions. For future confirmation rotate control selection independently of margin, block, winner and question wording. Treat a single common failure as a diagnostic investigation, with scope agreed in advance.

## Decision and next gate

The [bounded rule](phase4a4-stop.md) requires failure of specified shortcuts and correct paired mechanisms. The observed installation regularity relies on a real link in a deliberately constrained subset. It does not expose a key or invalidate the scheduled action. I found no wrong key or breach of the predefined engineering gates. Archive this version as exposed development evidence. No additional 4A cycle is needed to test basic numerical comparison.

For Phase 4B, first freeze eight new tables and all label, ordering, wording, runtime and failure rules. Retain the proposed **seven of eight complete plain tables per primary configuration**, requiring both directions under both row orders. Balance the location and identity of the larger value independently. Count failures on the scheduled denominator. Check fixed letters, fixed positions and answers that change only with the question direction. A system can consistently reverse labels on the same table, so four related answers do not provide four independent successes. Report the two policy wordings separately and investigate systematic reversals before attributing an effect to preparation. A failed primary configuration stays on hold.

Passing calibration would support a small exploratory comparison. It cannot establish that a larger model replaces semantic governance or a knowledge graph. That claim also requires independent business review, valuation controls, appropriate risk denominators, measured costs and separately authorised inference. This review runs zero calls.

## Reproduce the review

From the repository root, use the [frozen replay guide](phase4a4-replay.md) to create a fresh package, or point the following commands at the existing local package.

~~~sh
dest=runs/phase4a4/review
python3 -B -m readiness_bench.phase4a4 verify "$dest" | cmp - docs/phase4a4-evidence/decision.json
python3 -B tests/phase4a4_independent.py "$dest" | cmp - docs/phase4a4-evidence/independent.json
python3 -B -m tests.phase4a4_review_audit "$dest" | cmp - docs/phase4a4-evidence/critique.json
~~~

[Post hoc audit code](../tests/phase4a4_review_audit.py) · [Results and hypothetical changes](phase4a4-evidence/critique.json)
