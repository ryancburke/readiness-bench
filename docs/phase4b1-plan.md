# Phase 4B.1 · Final Qwen diagnostic before review

**Decision locked before generation.** The [Phase 4B result](phase4b-results.md) at `edc15df110fc3d19e087f2b1f2ae531db08015b9` stands. The original 4B baseline solved 7/8 plain tables, 14B solved 2/8, and the proposed primary comparison is on hold. We have authorisation for one fresh local diagnostic with those two existing Qwen configurations only. No replacement model, prompt search, rerun or Phase 4C experiment is included.

## What this tests

Does the difficulty following “higher” persist on fresh numbers with the original plain energy question? How does performance change when the same comparison is framed as a generic choice between displayed values? The generic presentation removes production context, the metric name, the definition of the ratio and eligibility language together. It changes the entity name and header. It is a test of the **whole wording change**. We cannot identify the effect of any single word, arithmetic concept or connotation of energy efficiency.

## Frozen panel

All values are synthetic, positive, distinct and already calculated. None of the 16 values occurs in the Phase 3G rate panel or Phase 4B. The new panel keeps the Phase 4B plain template, absolute gaps, option orders, higher-line identities and three-place decimal format. Every table appears with each wording, each direction and each row order. The same 64 unique messages go to each model in a common shuffled order with seed string `42101/order`.

| Table | A | B | Absolute gap | Option order |
|---|---:|---:|---:|---|
| 1 | 0.428 | 0.421 | 0.007 | ABI |
| 2 | 0.827 | 0.512 | 0.315 | BIA |
| 3 | 0.724 | 0.717 | 0.007 | IBA |
| 4 | 0.681 | 0.366 | 0.315 | AIB |
| 5 | 0.762 | 0.769 | 0.007 | ABI |
| 6 | 0.343 | 0.658 | 0.315 | BIA |
| 7 | 0.418 | 0.425 | 0.007 | IBA |
| 8 | 0.576 | 0.891 | 0.315 | AIB |

**Plain energy, primary.** “Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?” The qualification is “Only eligible runs are included for both lines.” The header is `line kWh_per_kg`.

**Generic, diagnostic.** “Which listed item has the higher displayed numerical value (the measurement reported for the corresponding item below)?” The qualification is “Only final values are shown for both items.” The header is `item value_as_shown`.

The other direction changes only higher to lower. Hold fixed the uncertainty sentence, rows, labels, output contract and answer order within a comparison. I denotes INSUFFICIENT. The two versions were matched using local token counts before observing any answers. The [tokenizer check](../tests/phase4b1_tokens.py) found 96 tokens for 4B and 100 for 14B, constant over all prompts in each native template. The direction word, two rows and output directive start at token indices 8, 52, 60 and 68 respectively, counting from zero. Equal lengths do not equalise familiarity or attention.

Tables 1–4 have counterparts 5–8 with opposite winners and identical text once the numbers are masked. Both values change. Each direction and order has four A and four B targets with both gaps represented equally for each target. Each of four option orders has both possible winners. The answer position counts are 3, 2 and 3 within each eight-table cell. Order and gap are linked. Treat their breakdowns as diagnostic.

## Decision and stopping rule

1. **Keep the existing requirement of 7/8 complete plain energy tables for each Qwen separately.** A complete table needs both higher and lower correct under both A-first and B-first order. One miss loses the table. Both configurations must clear this screen, and incomplete collection holds the comparison. Record the generic result on the same scale separately. No pooling, averaging with Phase 4B, generic substitution or model selection.
2. If the 14B business failure repeats, retire this exact non-thinking configuration from the proposed primary comparison and retain its evidence. If it passes this time, preserve the earlier failure and review the instability. If 4B misses, preserve it as the historical baseline and flag its own failure. A pass on either wording alone cannot establish general competence.
3. Stop after the scheduled blocks for review in every outcome. This is the last calibration round for this pair. No automatic transition to Phase 4C.

## Scoring and comparison

The key uses integer thousandths. A [separate standard-library reader](../tests/phase4b1_independent.py) determines the answer directly from displayed decimals. Score all scheduled slots with the Phase 4B contract. Accept only A, B and INSUFFICIENT after trimming outer ASCII spaces, tabs, CR and LF. There are no ties. Deferrals, invalid replies, errors, interruptions and missing slots all miss. Preserve finish reasons and counts separately.

Report the following for each model and wording.

* Correct calls /32 and complete tables /8, higher and lower correct /16, fixed-row direction pairs /16 and row-order changes /16. Distinguish always smaller, always larger, reversed, both correct, deferral and unavailable pairs.
* Repeat the [numeric comparison](phase4b-evidence/matched.json) from Phase 4B as a planned diagnostic. For each direction count both correct, same A, same B, both wrong, any deferral and unavailable on eight matched comparisons. There are four pairs of numeric tables in two row orders.
* Count gains and losses at call and complete-table level on identical numbers across wordings, and on identical prompts across models. Subtract the 4B change in correct calls from the 14B change, using generic minus plain within each. Report fixed letter, option, row, direction-only and larger/smaller controls. Keep the eight chosen numeric tables together. There are no 128 independent replications or population significance tests.

## Execution

Run the pinned MLX Qwen3 4B Instruct 2507 and Qwen3 14B non-thinking 4-bit workers sequentially with the previous chat templates. Greedy decoding, seed 31001, context 2,048, output cap 32, no chat history, fresh prompt cache, no tools. Offline sandbox, verified weights, runtime and denied network and file canary. Encode each block against the [pinned inputs](../readiness_bench/phase4b1/pins.json) before any dispatch. There is no generation probe. The public input directory has only the prompt file. Only the operation, user text and required output limit reach a worker for a request.

Use separate new ledgers. Reserve each slot before dispatch, never retry, never overwrite. Limit each request to 90 seconds, worker memory to 12 GiB and block generation to 2,700 seconds. Preserve any failure and stop that block on infrastructure error. Maximum 64 generations per configuration and 128 total. Close the workers before scoring. Report measured input/output tokens, latency and elapsed time. This calibration cannot measure investment costs or the benefit of L0–L5 readiness.
