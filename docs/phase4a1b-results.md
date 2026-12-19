# Phase 4A.1b · Meter histories and governing policy

**Decision — stop for review.** Both 48-factory blocks passed the [stopping rule](phase4a1b-stop.md) recorded in `0b01ba3` before panel generation. This closes the specified offline checks. Human clarity, business realism and the design of Phase 4A.2 remain open. No model was run and no reader response was collected.

[Replay and inspect](phase4a1b-replay.md) · [Decision record](phase4a1b-evidence/stop.json) · [Design](../readiness_bench/phase4a1b/design.json) · [Tests](../tests/test_phase4a1b.py)

## What the previous review exposed

The same business question applies throughout. Which production line has the higher official energy intensity, calculated as total eligible kWh divided by total eligible kg? A current plant rule takes priority over an inherited rule. Consistent duplicates count once. Missing or conflicting authority leaves both inclusion rules possible. Select a line if every admissible rule selects it. Otherwise return `INSUFFICIENT`. Explicitly identify conflicts in the separate authority task even when the action is stable.

On frozen v2, one procedure recovered every target from the readings, first assignment, later start dates, active notice counts by scope and the first active parent rule. It exploited the two-meter pattern, assumed the plant contradicted its parent and used unrelated notices to distinguish some duplicates from conflicts. It got **61,320 of 61,320** answers and **51,744 of 51,744** linked comparisons right. It still performed real arithmetic.

The [predecessor check](phase4a1b-evidence/predecessor.json) reruns that method and the 28 earlier diagnostics. It separately reconstructs 17 synchronized histories from v2's delayed transfers. Exchange the meter IDs on the two intervals opposite the first row's interval, leaving that row intact. Two transfers become renewals. The method cannot see the edit and chooses the wrong line in 17 of 34 policy cases. Those hypothetical cases are kept outside the archived v2 panel.

## What changes in 4A.1b

The [new schedules](../readiness_bench/phase4a1b/histories.py) use separate seeds. The events-first block (41131) assigns compatible meter histories to physical readings. The roster-first block (41189) constructs histories and places readings inside the windows. The methods share the question, routing constraints, quantity generator, notice templates, renderer and checks. Both are exposed development data. They offer a replication across two construction orders, with no external holdout claim.

Each block has 16 factories each with three, four and five observed meters. The base records contain eight readings, six notices and seven to eleven assignments covering each meter on days 1–20 without gaps or overlaps. A renewal can keep the same line. A transfer changes it. Two meters have simultaneous boundaries with separately varied renewals and transfers. Another meter moves twice on separate dates with readings in all three windows. Extra meters can be stationary. In total the two blocks contain 103 renewals and 302 transfers. Reporting days vary. Intervals include their start and exclude their end.

The [quantity sampler](../readiness_bench/phase4a1b/generate.py) starts with three production readings and one changeover per line. Each block crosses three meter counts with four ordered winner combinations under ALL and NORMAL and four combinations of near and wide gaps. Each of the 48 cells occurs once. Each winner combination occurs twice under each of six response orders. A near gap is positive and at most 3% of the higher intensity. A wide base gap is 5–65%. The generator retains rankable meter interventions. These design frequencies and gaps are artificial. They cannot estimate natural prevalence or financial stakes.

During development the events-first constructor could reject valid three-meter cases when the two earlier assignments had the same line. Allowing extra readings on the third meter's applicable interval restored feasible schedules. Both seeds, the comparison plan and the stopping thresholds stayed fixed.

For each meter intervention the first assignment, all observations, report date, notices, question and choices stay fixed. Only the two later meter IDs, one later destination line, or two adjoining endpoints change. The rule tests separately vary local agreement, a local rule without an active parent, duplicates and conflicts at each authority, inactive notices and report time. Some edits exchange labels with a dormant notice to keep total label counts fixed. Single-label edits provide a separate check. An unrelated group's start date moves independently under both duplicate and conflicting parent rules. Its activity must leave the authority, admissible totals and action identical.

## How to read the diagnostic counts

The following counts apply to **one representation and one guidance condition**. Each pair asks whether the procedure gets *both* answers right. Do not multiply the denominators by fourteen. A factory can supply changed and stable pairs under different rules. Tests enforce the same diagnostic results in each of seven views and both guidance conditions for the designated action comparisons.

| Action comparison | Changed pairs | Stable pairs | Procedure tested | Both right on changed pairs |
|---|---:|---:|---|---:|
| Exchange later meter IDs | 84 | 108 | First assignment and starts | 0/84 |
| Change a later line | 71 | 121 | Assume every renewal switches lines | 0/71 |
| Move a transfer one day | 87 | 105 | Use the first assignment | 0/87 |
| Active local rule agrees vs disagrees with parent | 96 | 96 | Notice counts and first parent label | 0/96 |
| Change the sole active local rule without an active parent | 48 | 48 | Same policy shortcut | 0/48 |
| Local duplicate vs conflict, balanced labels | 48 | 48 | Same policy shortcut | 0/48 |
| Inherited duplicate vs conflict, balanced labels | 48 | 48 | Same policy shortcut | 0/48 |

The procedure that sees all readings and joins but reduces policy to counts and the first parent rule is the strongest warning. On the old eight-state subset **within 4A.1b** it still gets 384/384 base actions right in each block. On the local-agreement pairs it gets one side wrong in every decisive pair across 48 factories. Seeing the same projection on two inputs with different correct actions makes joint success impossible for *any deterministic method limited to that projection*. Failure on these pairs establishes that the omitted information can matter. It cannot establish how a future model reasons internally.

The unrelated-group comparisons address the opposite error. Across 192 action pairs, no correct answer, governing authority or admitted totals change. The counting procedure nevertheless makes 48 unsupported choices on the conflict controls and 48 unnecessary deferrals on the duplicate controls. These errors have different business implications. Report them separately.

### Check the two blocks separately

A changed factory has at least one reversal. A stable factory has at least one unchanged choice. A clear reversal requires gaps of at least 5% on both sides under the same policy.

| Intervention | Events first, changed / stable / clear factories | Roster first, changed / stable / clear factories |
|---|---:|---:|
| Later IDs | 36 / 36 / 16 | 31 / 43 / 11 |
| Later line | 31 / 38 / 9 | 27 / 45 / 5 |
| Transfer date | 33 / 39 / 13 | 36 / 39 / 14 |

Each block needed at least eight changed and eight stable factories per meter intervention, and at least four clear reversals for later IDs and later lines. The second block clears the later-line minimum by just one factory. Each block has 24 distinct factories reversing on local agreement, local duplication and inherited duplication, above the eight required for each. The same 24 can contribute to multiple categories.

All 28 previous faulty procedures or their multi-meter extensions and four new ones fail a designated decisive comparison in each block. The [implementations](../readiness_bench/phase4a1b/shortcuts.py) include a first-row procedure extended by cycling remaining dates over extra meters, always switching, counting notices, and the combined reduction. Older calendar heuristics join unlabelled windows and match them to production dates with explicit tie orders. These extensions are choices. They do not enumerate all possible shortcuts. Invalid input shapes and parser failures cannot satisfy the gate. If a deliberately faulty allocation yields tied or undefined rates, that procedure explicitly defers. The reference action comparisons stay rankable.

[Full pair and error counts](phase4a1b-evidence/guards.json) · [Factory counts and panel hashes](phase4a1b-evidence/manifest.json) · [Intervention definitions](../readiness_bench/phase4a1b/cases.py)

## Coordinator review

The [inspection list](phase4a1b-evidence/inspection.json) covers 24 distinct factories, 12 per block. The HTML puts the question and records side by side and hides the answers until expanded. This is a deliberately selected teaching set. The 18 action pairs use each option order three times, nine with a goal and nine with steps. The 36 actions comprise 14 A, 14 B and eight deferrals. For changed action examples, every admissible comparison on both sides clears a 5% gap. A stable example can be close.

| Pair | What to check before revealing the key | Reference result |
|---|---|---|
| 1–2 | M3 and M4 exchange the later intervals in pair 1. In pair 2, should a different assignment always change the choice? | B → A, then B → B |
| 3–5 | Distinguish a renewal from a transfer, then check whether a boundary reading moves with the date. | B → A, B → B, A → B |
| 6–7 | Exchange the current and expired plant labels. Does the winner change when the governing rule changes? | B → A, then A → A |
| 8–9 | A plant can govern without an active parent. Check the effect of reversing its rule. | Defer → A, then A → B |
| 10–13 | Separate two agreeing notices from conflicting rules. A conflict need not force deferral when both rankings agree. | A → defer, B → B, B → defer, B → defer |
| 14–15 | Ignore the unrelated group's newly active notice, once with duplicates and once with a conflict. | A → A, then defer → defer |
| 16–18 | Check a sole notice, an opposing notice and a report date that moves independently of every record. | A → defer, defer → A, A → B |
| 19–20 | Resolve authority separately from the line choice. | Plant ALL → plant conflict, group NORMAL → group conflict |
| 21–22 | Follow the reading through the numerator and denominator for each line. | Both pairs change the totals and rates |
| 23–24 | Compare exact rates when rounded rates tie. Distinguish an empty eligible line from measured zero. | B is higher in 23. Pair 24 uses JSON `null` and an undefined ranking |

**Pair 1.** With production only, A starts at 403/461 and B at 542/544. Swapping the two later meter identifiers leaves plant totals unchanged. A now has 520/412 and B has 425/593. No change in the first assignment or start dates tells the solver that the winner has reversed.

**Pair 10.** Two matching plant notices admit ALL. A wins with 413/439 against 596/699. Changing one active label and compensating on a dormant notice introduces a conflict. Production only gives A 269/330 and B 574/549, so B wins under that rule. A choice is no longer justified. Pair 11 checks the danger of deferring automatically on any conflict.

## What we verified and what is still uncertain

- **Reference answers.** The generator records physical allocations and intended authority. Each public prompt is read back and solved by exact rational arithmetic and a separate SQLite implementation. They must recover the physical source and agree on every answer. Tests also reconstruct allocations and compare the final 48 displayed strings and answers. The shared business specification can still be wrong or ambiguous to a person.
- **Scope.** There are 80,136 unique texts, 70,560 linked comparisons and 3,308 distinct evidence inventories. The tasks comprise 52,416 actions, 16,800 authority checks, 5,460 metric checks and 5,460 threshold checks. Twelve hand-built boundary examples reuse the first twelve site histories, explaining the extra 168 texts in the first block. The effective design has 96 synthetic factories with repeated measurements. Any later uncertainty estimate must retain all versions of a factory together, pair models on the same inputs and report each block separately.
- **Representation.** The 11,448 L5 and EDGE comparisons preserve graph assertions. Token counts match within the controlled edits and between guidance conditions. Across three local tokenizer snapshots the largest wrapped input is 1,620 tokens. With 96 tokens reserved in 2,048, the minimum remaining space is 332. L5 adds 536–608 tokens over L4 on Qwen and 542–614 on Gemma in the base comparison. Different positions, lengths and serializations remain possible explanations for future differences. Textual graph evidence does not measure a deployed graph platform, retrieval system, semantic maintenance cost or return on investment. [Budget](phase4a1b-evidence/budget.json)
- **Residual cues.** A descriptive [screen](phase4a1b-evidence/screen.json) checks 24 visible features and all 276 pairs on the L0 goal-only base cases, predicting each option order from the other five. The best of 300 rules per state achieves 33–37 equivalent hits out of 48 in the first block and 32–34 in the second, against 24 for a constant prediction. Ties and unseen combinations receive half credit. These are selected maxima from the exposed data. Some states share targets. Treat them as a warning about pattern learning, with no significance claim or seed changes.
- **Remaining regularity.** The schedules deliberately contain a shared date, a twice-moving meter and a fixed number of readings. The policy vocabulary still has two admissible rules and one parent. This task measures controlled evidence use for one ranking decision. It cannot settle whether a more capable model needs less enterprise investment for equivalent decisions. The new structural comparisons must accompany the eight-state baseline in any later evaluation.

The [stopping decision](phase4a1b-evidence/stop.json) freezes this version for review. Reopen if a concrete shortcut passes the entire panel yet fails a valid matched business case, or if a reproducibility, scoring or specification error is demonstrated. Avoid repeatedly changing the sample after seeing its results. Review the examples and remaining scope before deciding on Phase 4A.2. Inference requires a separate decision.
