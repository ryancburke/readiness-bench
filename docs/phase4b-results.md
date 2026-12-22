# Phase 4B · Can the models compare two finished rates?

**Hold Phase 4C.** Qwen 4B passed the plain comparison screen at its boundary. Qwen 14B failed even after we removed policy language. Gemma 12B missed the same benchmark by one table in its separate transfer check. All 288 scheduled generations ran locally on the existing 4-bit models. No retries, incomplete requests, malformed responses or truncations occurred.

The central finding concerns **direction**. Qwen 14B answered every plain request for the lower rate correctly. It missed nine of the sixteen requests for the higher rate. A system that supplies the right number can still get a bad decision from this configuration.

[Plan locked before collection](phase4b-plan.md) · [Paired results](phase4b-evidence/comparison.json) · [Independent count](phase4b-evidence/independent.json) · [Replay](phase4b-replay.md)

## Decision under the frozen rule

Each entry gives **complete tables out of eight** followed by correct calls out of 32. A table needs all four answers right, higher and lower with A first and with B first. Only plain scores count toward the threshold of seven complete tables **for each Qwen separately**.

| Local configuration | Plain | Named policy | Alias | Decision |
|---|---:|---:|---:|---|
| [Qwen3 4B Instruct 2507](phase4b-evidence/4b/score.json) | **7/8** · 30/32 | 4/8 · 26/32 | 4/8 · 26/32 | Pass on plain |
| [Qwen3 14B, non-thinking](phase4b-evidence/14b/score.json) | **2/8** · 23/32 | 0/8 · 17/32 | 0/8 · 15/32 | Hold |
| [Gemma 3 12B Instruct](phase4b-evidence/gemma/score.json) | **6/8** · 30/32 | 5/8 · 29/32 | 2/8 · 25/32 | Transfer only |

**Why the stricter measure matters.** Qwen 4B missed both higher requests on table 2. Gemma missed the B-first higher request on tables 2 and 4. Their plain call accuracy is identical at 93.75%. One configuration has failures confined to one table and the other to two. The rule was fixed before seeing that split. It does not establish a meaningful population difference between them.

**Direct Qwen pairing.** On plain prompts both solved table 1. Only 14B solved table 2. Only 4B solved tables 3–8. At call level both were right 21 times, 4B alone nine times and 14B alone twice. The transfer model cannot replace a failed member of the planned comparison.

## What went wrong

### The numbers were already supplied

Here are the actual plain answers on two examples, selected after scoring. All prompts in this pair have identical text except for the rates when direction and row order are held fixed. The higher line changes. The two letters in each column show A-first then B-first.

| Rate table | Question | Correct | Qwen 4B | Qwen 14B | Gemma 12B |
|---|---|---|---|---|---|
| 2 · A 0.826, B 0.511 | Higher | AA | **BB** | AA | **AB** |
| 2 | Lower | BB | BB | BB | BB |
| 6 · A 0.357, B 0.672 | Higher | BB | BB | **AA** | BB |
| 6 | Lower | AA | AA | AA | AA |

Qwen 14B said A for every higher request on these two tables. On table 2 it looks perfect. On table 6 it picked the lower rate four times. Qwen 4B made the opposite higher-choice error. The gap was a substantial 0.315 kWh/kg in both. The corresponding records are lines 94, 52, 35, 89 and 57, 10, 17, 83 in the [4B](phase4b-evidence/4b/responses.jsonl), [14B](phase4b-evidence/14b/responses.jsonl) and [Gemma](phase4b-evidence/gemma/responses.jsonl) recordings.

### Direction and row order

For each wording there are 16 pairs of higher and lower questions with row order fixed. A separate set of 16 comparisons holds the question fixed and swaps the rows. The last column counts changes of answer on that swap, including changes to or from deferral.

| Configuration | Wording | Higher correct /16 | Lower correct /16 | Both correct /16 | Smaller twice | Larger twice | Pair with deferral | Row changes /16 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Qwen 4B | Plain | 14 | 16 | 14 | 2 | 0 | 0 | 0 |
| | Named | 11 | 15 | 10 | 5 | 1 | 0 | 2 |
| | Alias | 11 | 15 | 10 | 5 | 1 | 0 | 2 |
| Qwen 14B | Plain | **7** | **16** | 7 | 9 | 0 | 0 | 3 |
| | Named | 4 | 13 | 1 | 12 | 3 | 0 | 7 |
| | Alias | 4 | 11 | 2 | 8 | 2 | 4 | 7 |
| Gemma 12B | Plain | 14 | 16 | 14 | 2 | 0 | 0 | 2 |
| | Named | 16 | 13 | 13 | 0 | 3 | 0 | 3 |
| | Alias | 14 | 11 | 9 | 2 | 5 | 0 | 5 |

No configuration gave the opposite of the correct answer on **both** questions in a higher/lower pair. The common failure was to give one line for both questions. Swapping the labels in the scorer would destroy many correct answers.

* Qwen 14B on plain higher requests got 6/8 right when A was larger and 1/8 when B was larger. Its nine higher misses include five on small gaps and four on wide gaps. Neither policy wording nor close decimals alone explains the failure.
* Qwen 4B solved every table with the higher rate on B under both policy wordings, and none of the four with the higher rate on A. Its two policy variants yielded the same action on every matched prompt.
* Gemma got every B target right under all three wordings. All 12 of its misses across 96 calls were B answers when A was correct. With the named policy all three errors were B-first requests for the lower line. This pattern is consistent with sensitivity to answer identity and placement. It does not identify a mechanism inside the model.

### Does changing only the policy names help?

The two policy versions have the same token counts within a model. Replacing ALL/NORMAL with X/Y changes the definitions and active cue together. Every rate already reflects eligibility. The comparison needs no policy decision.

| Named → alias, 32 matched calls | Action changed | Correct → miss | Miss → correct | Miss → different miss | Complete tables lost / gained |
|---|---:|---:|---:|---:|---:|
| Qwen 4B | 0 | 0 | 0 | 0 | 0 / 0 |
| Qwen 14B | **12** | 5 | 3 | 4 | 0 / 0 |
| Gemma 12B | 4 | 4 | 0 | 0 | 3 / 0 |

For 14B the net decline of two correct calls conceals twelve changed actions. It chose INSUFFICIENT six times with aliases, all with X active. These were unnecessary deferrals on tables 1, 5 and 8. This sample contains no genuinely unresolved cases, so it cannot evaluate appropriate abstention. X is entangled with the small selection of option orders and rate tables.

On named ALL prompts 14B selected the first row 14/16 times. On named NORMAL prompts it chose the smaller rate in both directions in 7/8 pairs. This resembles [Phase 3G](phase3g-results.md). Phase 4B assigns different numbers to ALL and NORMAL, so the across-table difference here cannot isolate the effect of replacing one policy word. The plain arm shows that removing those words leaves a substantial problem. Plain also shortens the prompt by 24 tokens on either Qwen and 26 on Gemma.

## All eight tables

Each cell gives the number correct out of four on one underlying table. Only a 4 earns credit for a complete table. Tables 1–4 have A higher and tables 5–8 have B higher. The [locked design](phase4b-plan.md) lists the rates, gaps, option orders and policy mapping.

| Model and wording | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Qwen 4B plain | 4 | 2 | 4 | 4 | 4 | 4 | 4 | 4 |
| Qwen 4B named | 3 | 2 | 3 | 2 | 4 | 4 | 4 | 4 |
| Qwen 4B alias | 3 | 2 | 3 | 2 | 4 | 4 | 4 | 4 |
| Qwen 14B plain | 4 | 4 | 3 | 3 | 2 | 2 | 2 | 3 |
| Qwen 14B named | 2 | 2 | 2 | 2 | 2 | 2 | 3 | 2 |
| Qwen 14B alias | 0 | 3 | 2 | 2 | 1 | 2 | 3 | 2 |
| Gemma plain | 4 | 3 | 4 | 3 | 4 | 4 | 4 | 4 |
| Gemma named | 4 | 4 | 4 | 4 | 3 | 3 | 4 | 3 |
| Gemma alias | 4 | 4 | 3 | 3 | 3 | 3 | 2 | 3 |

**Frozen shortcut controls.** Always answering A, B, the first or last row, the earlier or later line option, or the larger or smaller number gives 16/32 plain calls and zero complete tables. A direction-only letter mapping also gets 16/32 but completes four tables. These are deterministic calculations. Scoring higher on call accuracy than a shortcut can coexist with completing fewer tables.

### Additional check after collection

We grouped the visible prompts by masking only the two decimal values. Every group contained two different numeric tables requiring opposite answers. For instance, tables 2 and 6 above form one such pair when row order and direction are fixed. To succeed, a configuration must change its answer in the correct direction as the values change. Each cell below counts pairs solved on both sides out of eight, four table pairs in two row orders.

| Model | Plain higher | Plain lower | Named higher | Named lower | Alias higher | Alias lower |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 4B | 6 | 8 | 3 | 7 | 3 | 7 |
| Qwen 14B | **1** | **8** | 0 | 5 | 0 | 4 |
| Gemma 12B | 6 | 8 | 8 | 5 | 6 | 3 |

For plain higher requests, 14B answered A on both sides in five pairs, missed both sides in two, and solved both sides in just one. All eight plain lower pairs succeeded. The two numeric values change together, so we cannot tell which digits the model used. These are the same recordings regrouped, with no new independent observations or change to the original decision. [Standalone check](../tests/phase4b_matched.py) · [All pairs with source line numbers](phase4b-evidence/matched.json)

## Execution and integrity

All three MLX workers ran sequentially on an Apple M4 Pro, with worker Python 3.12.12, MLX 0.29.3 and MLX LM 0.28.3. The models received the same 96 user prompts with their own chat templates and no prior conversation. The controller used Python 3.15.3. Each worker matched its frozen identity and input hashes. Network and file canary checks passed. The main and separate visible-text scorers agree for all 72 model, wording and table combinations.

| Configuration | Recorded / scheduled | Input tokens | Output tokens | Median time per request | Block seconds | Peak worker GiB |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 4B | 96/96 | 10,752 | 192 | 245 ms | 22.751 | 2.52 |
| Qwen 14B | 96/96 | 11,136 | 204 | 708 ms | 69.323 | 8.01 |
| Gemma 12B | 96/96 | 11,552 | 192 | 690 ms | 67.396 | 7.01 |

Block times exclude load and token preflight. All 288 replies ended normally, with 282 line choices and six explicit deferrals. All three original ledgers passed SQLite integrity and pairing checks. No external service, downloads or paid calls were used. A single run in fixed model order gives descriptive local timings only. These exclude data engineering, review, energy and business error costs.

## What this means for investment in readiness

The hypothesis is still open. The benchmark has shown why a larger model's smaller gain from prepared data could be misleading. A model that mishandles the final comparison can appear to gain little even if the preparation supplied exactly the right facts. We did not vary data quality, ontologies, graphs or procedural guidance in Phase 4B. Model size, training, template, quantisation and inference mode are bundled here. There are eight selected synthetic tables, all with the same units and decimal format. We cannot rank model intelligence or recommend spending from this evidence.

**Review decision.** Keep all results and the threshold. Retain 4B as the baseline, 14B as a documented failed configuration and Gemma as the transfer check. Keep the primary comparison on hold. The [Phase 4A limitations](phase4a4-critical-review.md), including pending independent human review and inconclusive reliability criteria, still apply.

**Proposed next step, subject to separate review.** Run at most one new, bounded diagnostic before reconsidering the model pair. On eight fresh balanced tables, compare the current plain energy question with a generic displayed-value question while keeping the numbers, labels, two directions and both row orders fixed. Use both existing Qwens, 64 calls each, no selection from multiple phrasings. Freeze the wording and length checks before collection. If only the generic task works, the business interface still fails. If the business failure persists, retire this 14B configuration from the primary comparison and predeclare a new comparator. A better result on a fresh panel cannot erase this one. Require a separate review of wording stability before authorising any readiness experiment.

A future business study should also compare a deterministic service that selects and compares the authorised metric. That measures the value of moving work into a data service. Keep that workflow comparison separate from the question of whether a model can use the same available facts with less enrichment.
