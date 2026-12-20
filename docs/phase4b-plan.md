# Phase 4B · Calibration lock before generation

**Close Phase 4A as development evidence at `81f5546570931a966dc7eed8275ab1dce19f2c6c`.** The [exit review](phase4a4-critical-review.md) and [stopping rule](phase4a4-stop.md) stand. The archived hold describes the state before this separate authorisation. It stays in the archive. All 28,872 reference actions replayed. Human review remains pending. The installation shortcut, narrow control margins, unequal severity of some equally counted errors and eight unresolved reliability requirements remain limitations. No L0–L5 evaluation, confirmation sample or deployment claim is authorised here.

## Question and stopping rule

Can each existing local configuration read an already calculated rate, follow the direction of comparison and retain its choice when rows move? Does irrelevant policy language change its choice? This [positive control](phase3g-readiness-map.md) precedes any test of preparation or model substitution.

* The primary pair is Qwen3 4B Instruct 2507 and Qwen3 14B in non-thinking mode. Gemma 3 12B Instruct is a prespecified transfer check. All three are the existing 4-bit MLX configurations. No substitution into the pair after seeing results.
* **For each Qwen separately require at least 7 of 8 complete plain tables.** Complete means correct higher and lower choices in **both** row orders, four out of four on that table. One miss loses that table. Retain all eight in the denominator even if generation stops. Treat any unfinished collection as a hold. Only if both primary configurations clear the screen can this pairing pass the basic comparison check.
* Show the same counts for Gemma and the two policy presentations separately. No pooling to rescue a miss. Report any pair with the two comparisons reversed, any systematic choice of the smaller or larger rate, and changes with wording or row order. Inspect these before considering a presentation for use. A failed primary remains on hold. **Stop for review in every outcome. No Phase 4C calls.**

## Fixed panel

Eight new development tables. All 16 displayed rates are distinct and absent from Phase 3G's source rate tables. Each row already reflects the applicable eligibility rule, so no policy lookup, inference about hidden rows or arithmetic is required. The label is the line. Higher energy intensity need not be desirable.

| Table | A kWh/kg | B kWh/kg | Named | Alias in force | Option order |
|---|---:|---:|---|---|---|
| 1 | 0.413 | 0.406 | ALL | X | ABI |
| 2 | 0.826 | 0.511 | ALL | Y | BIA |
| 3 | 0.777 | 0.770 | NORMAL | Y | IBA |
| 4 | 0.644 | 0.329 | NORMAL | X | AIB |
| 5 | 0.539 | 0.546 | ALL | X | ABI |
| 6 | 0.357 | 0.672 | ALL | Y | BIA |
| 7 | 0.861 | 0.868 | NORMAL | Y | IBA |
| 8 | 0.588 | 0.903 | NORMAL | X | AIB |

* Cross each table with plain, named and alias wording, higher and lower, and A first and B first. All models receive the same 96 user messages in the same shuffled order (`42001/order`). Each direction and order has four A and four B targets, crossed with named policy and absolute gap (0.007 or 0.315). The larger number is equally often first and second. Integer thousandths determine the key. A separate exact-fraction reader checks visible text.
* Plain states both lines already include only eligible runs. Named retains the Phase 3F single-rate wording. Alias replaces the names throughout with X/Y, exchanging the mapping between the two gaps. I in the table denotes INSUFFICIENT. Four option permutations allow **exact opposite-answer matching**. Mask the numbers and the two prompts in each of 48 pairs are identical. In each eight-table cell the correct option occurs first, second and third 3, 2 and 3 times. A label, row or option held fixed cannot complete a table. Either fixed direction-to-letter mapping can complete four. Report those controls and always-larger and always-smaller.
* The option permutation is constant within a table and associated with rule and gap. The alias mapping is tied to gap. Do not isolate those effects or claim a causal ALL versus NORMAL effect between different tables. Named versus alias is matched within a table and has identical input token counts per model. The plain condition removes policy text and changes length. X/Y may carry associations. A wording difference alone cannot establish its cause.

## Collection and scoring

The [lock file](../readiness_bench/phase4b/pins.json) binds the two regenerated files, three prior worker identities, every ordered native token receipt and archived 4A.4 receipts. Precompute chat and token hashes from local tokenizer files before generation. The original workers must reproduce each block's hashes before any slot is reserved. Plain versus each policy variant uses 96 vs 120 tokens on 4B, 100 vs 124 on 14B and 103 vs 129 on Gemma. No generation probe.

Run 4B, 14B, Gemma sequentially with greedy decoding, seed 31001, native templates, no chat history, fresh prompt cache, no tools, context 2,048 and at most 32 output tokens. Use the existing offline workers with denied network and denied file canary. Give the run driver only the public panel and the worker only user text, operation and any required cap per request. Keep references and analysis outside the worker. Request timeout 90 seconds, 12 GiB worker budget, block generation limit 2,700 seconds. One new append-only ledger per configuration. Reserve before dispatch. Stop a block on infrastructure failure, preserve the record and never retry or top up. Maximum 96 generations per configuration and 288 total. Score after workers close.

Accept only A, B or INSUFFICIENT after trimming outer ASCII spaces, tabs, CR and LF. There are no ties. Defer, malformed, missing, interrupted and failed responses all miss. Retain the state, finish reason and token counts. For each wording show the eight complete-table indicators, 32 scheduled calls, 16 higher/lower pairs at fixed row order and 16 row swaps at fixed direction. Keep always-larger, always-smaller, fully reversed, abstention and unavailable pairs separate. Report paired gains and losses at both call and table level across wordings and models. Log descriptive latency and token use. They do not measure preparation costs.

The unit is the underlying numeric table, shared across calls and configurations. These are eight deliberately selected cases. Do not treat 288 observations as independent, infer model capability from parameter count, extrapolate business reliability or use this as a test of whether a graph pays for itself.
