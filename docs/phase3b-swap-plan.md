# Phase 3B · Prespecified label-swap check

This is only the first 12 calls of the [Phase 3B proposal](phase3b-plan.md).
Stop for review after this check regardless of outcome. No second model,
external inference, weights, main panel or additional generation.

## Question and cases

When only the depot names A and B exchange places, does the model keep
choosing the same physical depot? Use the shipping-cost question from
[Phase 3A.1](phase3a1-results.md) with six fresh synthetic tables. Each
depot has two regular batches and one priority batch. The winner has the
higher ratio of total eligible USD to total eligible parcels.

Two tables supply the priority rule, one for each policy. In two others
both rules give the same winner. The last two have opposite winners under
the possible rules and no supplied policy. Each orientation has two A,
two B and two INSUFFICIENT targets. Check the source using integer cross
products and SQLite, then independently read the rendered tables with
exact fractions. No ties, answer-bearing metadata or precomputed totals
in the prompts.

The [pinned schedule](../readiness_bench/label_swap/panel.py) exchanges
only the six depot fields per table. Quantities, row order, policy, question
and response options stay fixed. Present each case once in each half,
with three swapped first. Both halves balance the three targets and the
first-row letters on decisive cases. Shuffle within halves with seed 32001.
Verify that each pair has equal token length, and that no prompt matches
the earlier calibration or pilot.

## Fixed execution

Use the identical local 4-bit Qwen3-4B-Instruct-2507 worker and
`last-32` instruction. One fresh user message per call, native template,
greedy decoding, seed 31001, 2,048 input-plus-output budget, up to 32
generated tokens. No tools, history, decoder constraint, extra smoke
generation or retries. Verify the full ordered tokenization before the
first generation. Reserve attempts durably before sending. Preserve raw
text and finish reasons. Keep failed, interrupted and unattempted slots.
Stop on identity, isolation or input drift, a 90-second request timeout,
a 12 GiB worker guard breach or a 10-minute run limit.

## Decision rule

Accept exactly A, B or INSUFFICIENT after trimming only surrounding
space, tab, CR and LF. Include all 12 scheduled calls in the denominator.
Report outcomes per presentation and the following paired measures.

- **Physical consistency** requires two valid depot choices with different
  letters in a decisive pair. Report both-correct and both-wrong switches
  separately. Same-letter choices, abstentions and unavailable replies
  never count as switches. Use all four decisive pairs as denominator.
- **Ambiguity** requires INSUFFICIENT in both presentations. Count
  unsupported depot choices out of four ambiguous calls, both-correct
  abstention pairs out of two and unavailable calls separately.
- **Review triggers** are any unavailable reply, the same depot letter
  in all eight decisive calls, or fewer than three physically consistent
  decisive pairs. Report every triggered condition. Compare with a
  constant letter and choosing the first row. A row-based shortcut can
  switch correctly under relabelling while choosing the wrong depot.

Six matched cases provide a descriptive diagnostic. Do not treat 12
presentations as independent observations or infer business readiness,
general model capability or the cause of an observed preference.
