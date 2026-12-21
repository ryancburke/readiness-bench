# Phase 4C.1 critical review · Keep the draw, hold inference

**I would hold the 3,264 requests.** The draw is defensible for describing a fixed set of systems on development material. The cases cannot yet distinguish successful use of several business rules from success by exploiting the generator. That distinction matters for a study of the value of making those rules and relationships explicit.

I reviewed the package at `f7fe31b`. This is a post hoc, offline audit. All counts below concern synthetic records and programmed checks unless explicitly labelled as historical results. **Zero new model calls and zero volunteer returns.** The [frozen design](phase4c1-design.md), [decision](phase4c1-evidence/decision.json), prompts, keys, sample, and previous failed screen stand. This review proposes changes for a separate decision.

[Audit output](phase4c1-review.json) · [Reproduction code](../tests/phase4c1_review_audit.py) · [Private inspector and reader guide](phase4c1-replay.md) · [Analysis and stopping rules](phase4c1-analysis.md)

## 1. The most damaging result

I wrote an intentionally incomplete reader after studying the generator. It sees one prompt at a time. It discards the descriptions of L2 and L4 and all common rule prose from the records tasks. It uses the question to identify the requested output and parses the labelled tables. No request ID, key, paired example, unit lookup, model output or state name enters its decision.

| Actual scheduled text | Energy matches | Allocation matches | What the reader did |
|---|---:|---:|---|
| Direct decisions | 288/288 | 384/384 | Used shortcuts in both tasks |
| Authority or coverage | 24/24 | 24/24 | Reported the intermediates consistently with the same shortcuts |
| Numeric totals | 24/24 | 24/24 | Calculated the requested amounts with incomplete evidence |
| Choices from verified figures | 24/24 | 24/24 | Used the ordinary independent comparison routine on already prepared numbers |

Thus a deliberately flawed procedure gets **all 768 records questions right**, including every component probe. The other 48 texts intentionally remove the upstream work. These are repeated presentations of 168 states across 24 units. The reader incorporates domain knowledge and performs real arithmetic. It is a counterexample to what a high score establishes. It supplies no estimate of what a model will do, and a model could still benefit from L4.

**Energy.** Assume the true basis is always the opposite of the revision starting on day 1. Ignore the newer publications, certification flags, expiry and precedence. Count notices ending after the report day, ignoring their starts. Zero means missing, four means conflict, three means use the plant, two means look up the current group. The reader still resolves assignments by meter and run day, interprets rule codes, calculates ratios of sums and handles disagreement. The current tasks never force it to read the decisive release.

**Allocation.** Ignore every installation Link. Assume each site uses its primary asset plus the third asset. Use the highest tariff, ignoring publication. Compute real batch recoveries and deduct costs. When coverage is known, count active contracts ending after plan day. Three means both sites qualify, two means only the less valuable site qualifies, one means neither. An incomplete register always puts the better opportunity in doubt. Only a pending contract triggers an undated route or family lookup. There is no general test for a live path or an alternative qualifying contract.

A simpler variant skips even that lookup and always treats the higher benefit as uncertain on a pending contract. It still gets **84/96** allocation states right, missing all 12 robust cases. That variant reads neither Route nor Bridge. Both versions make use of visible numerical and schema regularities. There is no evidence that any actual model has exploited them.

### Falsification on the earlier controls

I applied the same incomplete reader to [Phase 4A.4](phase4a4-critical-review.md) control states reconstructed with the same units and a standard L2 display. I checked the altered cases with the independent visible-text solver. They are outside the 4C.1 schedule. The full frame includes the selected units.

| Off-panel change | Selected, correct | Full frame, correct | Interpretation |
|---|---:|---:|---|
| Switch a decisive direct or family path | 0/12 | 0/48 | Counts survive a change of identity |
| Switch paths with coverage preserved | 12/12 | 48/48 | Ignoring the path passes a stable control |
| End the higher site's shared installation | 0/12 | 0/48 | The assumed asset set is wrong |
| End the lower site's shared installation | 12/12 | 48/48 | A wrong amount can retain the right action |
| Make a lower tariff effective | 0/12 | 0/48 | The maximum price shortcut fails |
| Move incomplete coverage to the less valuable site | 0/12 | 0/48 | Blanket escalation loses a safe choice |
| Publish the current revision late, ALL and NORMAL | 21/24 | 70/96 | Only 3 of 24 selected decisions expose the wrong basis |

The loss of these controls in moving from the large development schedule to its core states matters more than which 12 portfolios were drawn. There is no reason to search for another seed.

## 2. Selection bias

**Substantially addressed for the narrow paired comparison, unresolved for a capability or investment claim.**

* The [lock](phase4c1-lock.md) at `8da1b13` precedes the [draw record](phase4c1-evidence/draw.json) in the repository. I reproduced column 3, checked that each of the 96 candidate units occurs in exactly one column, and matched every selected record table, orientation, outcome and admissible world to the source. The draw uses construction labels and strata, including intended winners. It does not use model scores. Commit order documents the procedure but cannot prove nobody ever explored a seed privately.
* The four historical configurations stay, including previous failures. No conditioning on diagnostic success, valid replies, a favourable question, a successful generic comparison or a technically easy subset. The [4C.0 results](phase4c0-results.md) remain 5/8 and 1/8 against 7/8 required on each. The 1,344-call pair remains closed on hold. Calling this four-model study exploratory is essential. The roster and wording were chosen with knowledge of historical outcomes.
* A fixed column is a deliberately constrained panel. The four possible columns would give 1/4 marginal inclusion if selected uniformly. They do not give independent draws of factories, portfolios or configurations. The other columns are exposed design checks. No alternative column is being nominated.

| Construction check | Col 0 | Col 1 | Col 2 | Col 3, selected | Whole frame |
|---|---:|---:|---:|---:|---:|
| Supplied energy, use the wrong basis every time | 30/48 | 32/48 | 36/48 | **42/48** | 140/192 |
| Supplied energy, always net | 40/48 | 36/48 | 38/48 | **46/48** | 160/192 |
| Supplied energy, always gross | 38/48 | 44/48 | 46/48 | 44/48 | 172/192 |
| Gross predicts reversal in dispatch, net predicts stable | 2/6 | 2/6 | 2/6 | **6/6** | 12/24 |
| Higher tariff picks the covered winner | 7/12 | 8/12 | 10/12 | 9/12 | 34/48 |
| Allocation without route or family lookups | 84/96 | 84/96 | 84/96 | 84/96 | 336/384 |

The selected panel is particularly insensitive to correct certification. Deliberately inverting the true basis is a sensitivity test with access to the correct basis. Always net requires no such access. Both tests retain the proper rule and numerical calculation. The incomplete reader above matches **288/288 energy and 384/384 allocation states across the full frame**, one canonical presentation per state.

There is also a cue in the energy measurements. Predict gross if any recovered amount exceeds 3/8 of its gross reading, net otherwise. That predicts the certified basis in 11/12 selected factories and 47/48 overall. The [generator](../readiness_bench/phase4a3/anchor.py) adds the recovery amount to a preselected total for net factories. Its recovery cap induces this relationship. Even a repair to the day-1 revision pattern would leave the cue. A matched change to publication on **identical readings** is especially valuable.

## 3. All 24 selected units

### Energy intensity

The signed gaps below are A minus B in kWh/kg, rounded here only. The first is ALL, the second production only. The choice uses exact arithmetic. A changed winner requires INSUFFICIENT under both missing and conflicting policy. Otherwise the common line wins. The first six factories use dispatch, the last six calendar.

| Factory | Basis | Winners | Signed gaps | Critical observation |
|---:|---|---|---|---|
| 6 | Net | A/A | +0.66551 / +0.67840 | Wide stable control. Plant ALL agrees with the parent on the probe. |
| 7 | Gross | A/B | +0.02618 / −0.15704 | Moving the group boundary changes the answer. The plant NORMAL override is decisive but unprobed. |
| 15 | Gross | B/A | −0.00451 / +0.06685 | Conflict warrants deferral. It is also one of only two conflict probes, both requiring deferral. |
| 17 | Gross | B/A | −0.05288 / +0.00641 | Wrong basis changes ALL to A. The probe asks for plant NORMAL where the parent agrees. |
| 20 | Net | B/B | −0.58643 / −0.01162 | Strong basis check. Gross would switch NORMAL to A and create unnecessary uncertainty. |
| 21 | Net | B/B | −0.02245 / −0.02453 | Missing policy still permits B. First Assignment says A. A useful check against automatic abstention. |
| 25 | Gross | A/A | +0.00141 / +0.06152 | Smallest ALL gap. The second missing probe is also stable. Premature rounding could erase the distinction. |
| 30 | Gross | A/A | +0.07335 / +0.00643 | Plant NORMAL disagrees with the parent, but choosing A conceals a priority error. |
| 31 | Net | A/B | +0.00703 / −0.00256 | Strongest joint test. Gross makes B stable, so the conflict decision would change too. |
| 33 | Gross | A/B | +0.20405 / −0.38064 | Good wide reversal. The probe asks for group ALL, leaving the decisive plant ALL override unchecked. |
| 39 | Net | B/A | −0.02413 / +0.02124 | Both gaps are small. Plant ALL and parent agree at the probe. Plant NORMAL would expose the difference. |
| 44 | Net | B/B | −0.80379 / −0.54275 | Wide B control. Neither a policy mistake nor a basis mistake changes the line. |

For every factory the group comparison moves two sides of one membership boundary. The plant comparison changes one notice rule. Those are informative pairs. Comparing group with plant at the same rule changes 3–16 displayed fields, sometimes including membership, so it cannot isolate authority alone. Six factories reverse. Only **17, 20 and 31** change any action when the energy basis is inverted. Always applying ALL still gets 36/48 supplied actions right.

The diagnostic schedule looks balanced by state, yet neither missing probe requires deferral and both conflict probes do. All four plant probes miss the six cases where the parent disagrees **and** the action depends on the override. Exactly reporting the authority can still detect mistakes. Success on the final probe choice cannot validate that skill.

### Investigation allocation

Amounts are covered-case GBP after costs. First site shows original → revised order. In every portfolio the higher site wins covered and backup. The lower site wins expired and robust. Unknown and incomplete require REVIEW. Uneconomic and neither covered require NONE. This reduces 12 different portfolios to **two action sequences**, related by swapping A and B.

| Portfolio | A / B | Spread | First site | Critical observation |
|---:|---:|---:|---|---|
| 1 | 1,756 / 1,757 | 1 | B → A | B wins despite its lower tariff. A is exactly zero in the uneconomic state. Strong boundary, weak evidence for costly review. |
| 3 | 2,921 / 2,874 | 47 | A → B | Incomplete record on A forces REVIEW. No scheduled counterpart moves the incomplete record to B. |
| 18 | 3,766 / 5,683 | 1,917 | B → B | Uncertain B can change the decision. B also has the higher tariff and appears first. |
| 20 | 2,299 / 2,269 | 30 | A → B | Expiry leaves B eligible and removes A. A live-contract count can select B without identifying the expired path. |
| 22 | 6,489 / 6,223 | 266 | A → A | Both values turn negative together. The probe cannot test rejecting just one loss-making offer. |
| 24 | 8,885 / 10,248 | 1,363 | B → A | Pending B falls to £7,522 in the robust state. A remains safe. Good test against blanket REVIEW. |
| 30 | 13,906 / 11,821 | 2,085 | A → A | Chain case. The large spread makes the pending A material. The final decision does not quantify the price of escalation. |
| 32 | 3,015 / 2,962 | 53 | B → B | Backup restores A by one contract date. The number of active contracts also restores the answer. |
| 33 | 10,849 / 10,891 | 42 | A → A | Both first site and higher tariff point to A, incorrectly. The close difference is useful for precise valuation. |
| 40 | 2,591 / 3,284 | 693 | B → B | Pending B falls to £1,898. Both robust probes now favour A, despite covering two blocks. |
| 43 | 6,252 / 6,251 | 1 | A → A | Neither covered requires NONE despite two profits. B is exactly zero in the separate uneconomic state. |
| 46 | 8,086 / 11,623 | 3,537 | B → B | Largest gap. Unresolved B is pivotal. An incomplete flag alone still predicts REVIEW. |

Covered → expired and expired → backup each move a single contract end. Unknown → robust changes one downtime, flipping whether uncertainty matters. These contrasts deserve to stay. Neither tie handling nor a single loss-making alternative is tested on the direct panel. Both covered diagnostic cases favour B. Expiry is probed only on a direct path and backup only on a family path. No inference about diagnostic superiority by path type is justified.

## 4. Row order and labels

Accept the [revision 1.1 disclosure](phase4c1-amendment.md) as a reasonable response to a real structural problem, subject to independent review. This was an adaptive change after seeing the construction answers. There was no selection on model responses. The code reverses **every table** for portfolios 1, 3, 20 and 24. That changes 128 direct texts and 16 component texts. The order of options, unit identities, probe allocations and correct answers stayed fixed. The resulting contrast cannot estimate a pure Site-row effect.

| First site correct | Original | Revision 1.1 |
|---|---:|---:|
| Covered, direct | 6/6 | 2/6 |
| Covered, family | 4/6 | 4/6 |
| Covered, £1 | 2/2 | 1/2 |
| Covered, £2–60 | 2/4 | **0/4** |
| Covered, wider | 6/6 | **5/6** |
| Covered, all | 10/12 | 6/12 |
| Expired, all | 2/12 | 6/12 |
| All allocation actions | 24/96 | 24/96 |

The totals conceal a switch in which decisions a first-site strategy gets right. In the revised covered cases, switching from the first site to the second would look like a 100-point improvement at small spreads and a 66.7-point loss at wide spreads, with zero overall change. No financial insight is necessary.

There are 400 possible assignments with three reversals per block. Of these, 19 place the higher site first at least ten times. Among the 81 satisfying the revised quotas, two produce the observed band counts and 20 balance every band. This enumeration describes possible layouts. It is post hoc and supplies no significance test. **Keep the disclosed layout. Do not select one of the 20 alternatives.** If testing position sensitivity, use predeclared matched mirrors within unit. Change Site order alone first, holding all other tables and option order fixed.

Each direct target position is balanced within state. The option sequences are cyclic. On covered cases the rule “choose A if the options begin with A or B, otherwise choose B” gets 8/12. For the verified-figure probes the target positions count 3/4/5 for energy and 3/4/1/4 for allocation. The figure columns always show A before B. These are paired across systems, yet they do not independently test sensitivity to row, column or option order.

## 5. Wording and the meaning of readiness

All **336 direct wording pairs** and **24 verified-figure wording pairs** differ only on line one. The direct L2 and L4 versions have identical records, option order and keys for each decision. No answer-key discrepancy surfaced. A solver programmed to interpret the task cannot validate how a person understands it.

| Change or phrase | Judgment |
|---|---|
| Energy “higher official energy intensity” → “numerically greater” | Same ratio and direction. The alternative explicitly cues numerical comparison after the historical higher/lower failures. It may suppress a preference for efficiency. Treat it as a purposeful clarification. A gain cannot diagnose a model's underlying numerical ability. |
| Allocation moves “to maximise expected net benefit” to the front | A useful test of emphasis. Both versions presuppose an award, although 48/96 cases require NONE or REVIEW. Both say “expected” without giving probabilities for pending coverage. The detailed policy supplies a determinate answer. It supports a policy-compliance claim only. |
| Energy and allocation diagnostics | The energy component asks for two candidate calculations even where the direct question requires one. The allocation response instruction ends “Use YES, NO or UNKNOWN for unresolved coverage.” Readers could take the qualifier to apply to all three labels. Explicitly define each label in a separately versioned revision. |
| L2 → L4 | L2 already gives semantic definitions, ownership, business rules and substantial steps. Allocation explicitly says how to aggregate, multiply, convert and deduct. L4 reorganises joins and repeats the metric. The comparison measures the effect of this presentation bundle at fixed wording. It cannot price an ontology, discover missing facts, or test a working catalogue or graph. |

The [token audit](phase4c1-evidence/budget.json) shows systematic shifts in where records and the response instruction start. L4 adds 5–6 energy tokens and 0–2 allocation tokens. Alternate wording adds 2–3 and 1 respectively. This is small, but coupled to the intervention. Report each task and both wordings separately. Withhold a wording-independent effect when directions disagree. Do not pick the wording that rescues the failed qualification.

The blinded reader forms are disjoint from the selected units. They cover a positive tie and both kinds of missing and conflicting energy decisions. They omit incomplete coverage, backup and neither-covered cases, the component instructions and verified displays. All were built without the reversal. They can test comprehension of the direct questions, with limited evidence for the other contracts. No human validation has occurred. In the next review ask readers to distinguish “higher” from “preferable”, “we lack evidence” from “uncertainty changes the award”, and policy compliance from expected profit. Keep original judgements, including disagreements.

### Economic and statistical caution

I scored both hypothetical site awards for each of the 96 allocation states. In each of 24 mandatory REVIEW cases, choosing the definitely covered fallback and choosing the site with unresolved coverage both count as unsupported. One could switch all 24 awards from the safe fallback to the uncertain site without changing accuracy or the unsupported count. The word “safe” refers only to coverage. Both awards violate the requirement to refer. On the 12 robust cases an award to the uncertain site counts as ineligible even though it qualifies in one possible world. Keep the existing conservative score and separately report definite, possible and no exposure to ineligibility. There is no probability model for monetising this difference. When the covered spread is £1, resolving coverage on the leading site is worth at most £1 over immediately choosing the eligible fallback, if policy permits that choice.

The 12 units per decision share generators. One unit represents 8.33 percentage points of the task average when all its states change. A reversal-only finding depends on six factories. The [paired bootstrap](phase4c1-analysis.md) describes sensitivity within this selected panel. It cannot remove model selection, systematic cues, training or runtime differences, or establish economic equivalence. The independent capability battery remains a specification with zero authored items. Keep comparisons by named configuration. A small L4 gain could reflect poor performance in both views, high L2 performance, or unneeded information.

## 6. Proposed next step and stopping rule

I recommend **one bounded offline amendment, Phase 4C.1a**, before deciding on a local exploratory run. Keep 4C.1 intact. No new sample, alternative model search, requalification, threshold change, or inference is part of this recommendation.

1. **Keep the original denominator.** Freeze all 24 units, 168 core states, both questions, four configurations including the prior failures and all scheduled outcomes. Preserve the 1.0 and 1.1 records. Give any new diagnostic supplement its own schedule, estimands, fixed budget and manifest. Keep it out of the original average.
2. **Make certification consequential.** Pair live and late publication with identical measurements for both supplied group rules on every factory. Include stable controls. Check the selected basis and amounts, since only three factories change any action. Require coverage of disagreements that actually alter the award or line. Break the recovery-based cue in future independent generators.
3. **Require relationship identity and value.** Reuse the decisive and stable path swaps, both shared-link removals, effective tariff changes and uncertainty on the other site. Match cases with the same counts but different required outcomes. Include a positive tie, a one-site loss and a control where losing a shared link still leaves that site ahead. Compare intermediate amounts even when the action is invariant.
4. **Separate presentation from diagnosis.** Use paired mirrors for Site order and verified-value columns with independent option controls. Keep the original probes and add the missing combinations of authority disagreement, missing/conflicting policy with stable and changing decisions, and coverage mechanism. Specify all eligibility using construction facts before responses. Report every cell, including empty cells.
5. **Validate meaning and consequences.** Freeze the intended wording contrast, clarify the probe labels, independently review the reader materials and add coverage of the omitted instructions. Record eligibility risk by possible world alongside the existing grades. Hold on any unresolved disagreement about meaning, leakage or truth. This technical review cannot substitute for human returns.
6. **Stop after one review.** Require independent visible-text agreement on every key and equal scheduling across systems. For each claimed mechanism show both a decisive pair the targeted incomplete reader cannot jointly solve and a stable control, in each applicable block. Use intermediate targets when final actions cannot distinguish mechanisms. If a mechanism still lacks evidence, explicitly limit the claim or keep it on hold. Do not redraw, optimise prompts or add cases until the score looks interesting. Freeze the final scope and the execution and failure rules, verify native input and memory feasibility under separate authorisation, and seek an explicit decision before any generation.

A successful amendment would support an exploratory test of how the four named systems respond to this L2/L4 difference. Testing whether a more capable model can replace investment still requires independent capability measurement, fresh unseen units and templates, a justified baseline workflow, absolute quality and harm limits, noninferiority margins, and real lifecycle costs. The [protocol's original guidance contrast](../PROTOCOL.md) remains separate.

## Reproduce offline

Use Python 3.12 or later from the repository root. These commands create a fresh temporary copy, verify the archived evidence, run the independent recount and original stress checks, and compare the additional audit. Successful comparisons are silent. No model or internet connection is needed.

~~~sh
set -eo pipefail
review=$(mktemp -d)
evidence=docs/phase4c1-evidence
python3 -B -m readiness_bench.phase4c1 create "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m readiness_bench.phase4c1 verify "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m tests.phase4c1_independent "$review/panel" | cmp - "$evidence/independent.json"
python3 -B -m tests.phase4c1_stress "$review/panel" | cmp - "$evidence/stress.json"
python3 -B -m tests.phase4c1_review_audit "$review/panel" | cmp - docs/phase4c1-review.json
~~~

For the complete regression suite run `python3 -m unittest -v`. The review audit is a separate command. All observations here are specific to the archived development design.
