# Phase 4C.0 · One paired qualification screen

**Frozen before either model answers.** Follow the [Phase 4C proposal](phase4c-proposal.md), starting from `c5353999990285366817df509e107d5fc4144cc3`. Compare the [historical baseline](phase4b1-closure.md) with one new candidate on a fresh panel. This screen tests instruction following on two already calculated rates. It has no readiness treatment. Neither model is assumed to be more capable.

## Decision and stop

Each configuration must solve **at least seven of eight business tables**. To solve a table, get all four requests right (higher and lower, each in both row orders). Any missed threshold or incomplete collection holds the proposed comparison. Generic wording is diagnostic only. Keep the 4B baseline and its history whatever happens. No pooling with earlier panels, prompt variants after inspection, replacement models, retries or repeat screens. **Stop for review after both blocks even if both pass.** No Phase 4C.1 calls or case selection.

## Paired inputs

Both workers receive the same 64 single-turn messages in the same shuffled order. Cross eight tables with the two [Phase 4B.1 wordings](phase4b1-plan.md), higher/lower and A/B first. The primary question asks for the line with higher or lower official energy intensity. The generic question asks for the item with the higher or lower displayed value. Each frame retains its original question, qualification and header. Domain language, ratio definition and eligibility change together. Within a matched pair the numbers, direction, row order, uncertainty instruction and options are identical. I denotes INSUFFICIENT.

| Table | A | B | Absolute gap | Options |
|---|---:|---:|---:|---|
| 1 | 0.589 | 0.582 | 0.007 | ABI |
| 2 | 0.738 | 0.423 | 0.315 | BIA |
| 3 | 0.720 | 0.713 | 0.007 | IBA |
| 4 | 0.830 | 0.515 | 0.315 | AIB |
| 5 | 0.470 | 0.477 | 0.007 | ABI |
| 6 | 0.493 | 0.808 | 0.315 | BIA |
| 7 | 0.787 | 0.794 | 0.007 | IBA |
| 8 | 0.316 | 0.631 | 0.315 | AIB |

Use integer thousandths from 300 through 950. Exclude all rates from the Phase 3G, 4B and 4B.1 controls and those already selected. For each Phase 4B.1 row in order, keep the gap, larger line, option order, whether values share a tenths and hundredths prefix, and ordering of the final digits. Draw from eligible pairs in ascending order of the smaller number with Python Random seeded `43001/rates`. Shuffle the complete schedule separately with `43001/order`. The [test](../tests/test_phase4c0.py) regenerates the values and compares masked prompts to Phase 4B.1.

Tables 1–4 match 5–8 in all nonnumeric text with opposite winners. Both values change. Each wording × direction × row order has four A and four B targets, two of each per gap. Each of four option orders has both targets. Correct positions occur 3, 2 and 3 times. Gap and option order are linked. Treat breakdowns as diagnostics. Eight selected tables are the units for the rule. The 128 calls are correlated observations, with no population test or reliability guarantee.

## Attribution and scoring

The private key uses integer comparisons. A [separate reader](../tests/phase4c0_independent.py) parses decimals directly from public messages. Use the existing exact action scorer after trimming outer ASCII space, tab, CR and LF. There are no ties. INSUFFICIENT is unnecessary abstention. Invalid replies, failed, interrupted and missing attempts all miss. Retain every scheduled slot and finish reason.

Report correct calls and complete tables separately per model and wording. Show direction by target and row order, changes on row reversal, higher/lower consistency, and opposite-winner pairs by direction. Show paired gains and losses at call and table level across models and within each wording change. Subtract the baseline's generic-minus-business change in correct calls from the candidate's. Report deterministic fixed-label, row, option, direction and magnitude controls separately. No finding here establishes a cost saving, a general model ranking or the effect of semantic investment.

## Frozen execution

* Run Qwen3 4B Instruct 2507 first using the unchanged Phase 3A environment and worker, then [Qwen3.5 9B MLX 4-bit](https://huggingface.co/mlx-community/Qwen3.5-9B-4bit/tree/8b2b98c00a6b4d291155e4890773ca8f769aee53) text only, thinking off. Both are 4-bit with groups of 64. Use the isolated [9B dependency lock](../readiness_bench/phase4c0/requirements.txt) and [snapshot](../readiness_bench/phase4c0/model.json). The baseline runs MLX LM 0.28.3 and the candidate 0.32.2. Runtime, architecture, training, size, native template and tokenization differ.
* Verify worker, network denial, denied file canary and all [input receipts](../readiness_bench/phase4c0/pins.json) before dispatch. Independent [tokenizer replay](../tests/phase4c0_tokens.py) and worker preflights found fixed input lengths of 96 (4B) and 103 (9B). Direction, first row, second row and directive start at zero-based indices 8/52/60/68 and 8/55/63/71 respectively. The 9B assistant prefix ends with an empty thinking block. Stop IDs are 248044 and 248046. Within each worker the layouts match across wordings.
* Send only the operation, user text and required cap from a public-only directory. No keys, history, tools or prompt cache sharing. Greedy decoding, seed 31001, 2,048 context, 32 output tokens, no truncation. One local Metal worker at a time, 12 GiB per worker, 90 seconds per request, 2,700 seconds per block. Record tokens, request latency, peak memory and block duration. Block order and differing software limit performance comparisons. Long business inputs remain untested.
* Encode-only checks generate zero answers. Use new write-once ledgers. Reserve before dispatch, stop a block on infrastructure failure, preserve all attempts. Maximum 64 generations per worker and 128 total. Close both workers before scoring.
