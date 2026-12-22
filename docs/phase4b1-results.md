# Phase 4B.1 · The same numbers under two questions

**Keep Phase 4C on hold.** Neither existing Qwen configuration cleared the unchanged business screen. Both answered every generic comparison correctly. Retire this non-thinking Qwen 14B configuration from the proposed primary comparison, retain 4B as the historical baseline with a recorded miss, and close calibration for this pair.

This is evidence that the way we ask for a decision can change the result even after an authoritative system has calculated both numbers. We still have no L0–L5 evidence on how much preparation a more capable model needs.

[Plan fixed before inference](phase4b1-plan.md) · [Paired comparison](phase4b1-evidence/comparison.json) · [Independent count](phase4b1-evidence/independent.json) · [Offline reproduction](phase4b1-replay.md)

## The decision

We ran 128 real local generations on eight fresh synthetic tables. Each model saw each table with two wordings, two directions and two row orders. The requirement for each model was **seven of eight complete tables on the original plain energy question**. One miss in four loses the table. Generic performance was diagnostic only.

| Configuration | Energy tables | Generic tables | Energy calls | Generic calls | Decision |
|---|---:|---:|---:|---:|---|
| [Qwen3 4B Instruct 2507](phase4b1-evidence/4b/score.json) | **6/8** | 8/8 | 30/32 | 32/32 | Below threshold |
| [Qwen3 14B, non-thinking](phase4b1-evidence/14b/score.json) | **3/8** | 8/8 | 23/32 | 32/32 | Repeated failure |

Each model repeated its exact higher and lower call scores from [Phase 4B](phase4b-results.md) on different numbers. Which tables contained the errors changed. The 4B model previously missed twice on table 2 and passed at 7/8. This time one error each on tables 2 and 4 brought it to 6/8. The 14B model moved from 2/8 to 3/8. The two sets of eight remain separate. A single changed answer could have moved 4B across the threshold. Neither result estimates business reliability.

## What changed when we changed the wording?

All 11 errors on the energy task occurred when the question asked for the **higher** value. Every one changed to a correct choice with generic wording. No correct answer changed to a miss. The numbers, decimal format, line letters, row order, option order, uncertainty sentence, response format and native token counts stayed fixed within each matched comparison.

| Model | Energy higher | Energy lower | Generic higher | Generic lower | Energy → generic gains / losses |
|---|---:|---:|---:|---:|---:|
| Qwen 4B | 14/16 | 16/16 | 16/16 | 16/16 | 2 / 0 |
| Qwen 14B | **7/16** | 16/16 | 16/16 | 16/16 | 9 / 0 |

Switching to generic wording raised accuracy by 6.25 percentage points for 4B and 28.125 points for 14B. The difference is 7/32, or 21.875 points. **Both models reached the ceiling.** The difference in gains therefore equals the original accuracy gap exactly. It cannot independently establish that a larger model benefits more from simplification.

This was a matched change to the whole presentation. The question, qualification and column names changed together. The energy wording includes a production context, a ratio definition, units and eligible runs. The generic version explicitly refers to the displayed value. The comparison cannot separate these influences. It cannot tell us whether the model confused lower energy use with a better outcome, tried to recompute the ratio or followed some other association.

## A concrete failure

Table 6 shows **A = 0.343** and **B = 0.658**. With A first, both prompts end by offering B, INSUFFICIENT and A, in that order. Both ask for the higher value. B is unambiguously correct.

| Visible question | Qwen 4B | Qwen 14B |
|---|---|---|
| Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)? | B | **A** |
| Which listed item has the higher displayed numerical value (the measurement reported for the corresponding item below)? | B | **B** |

Reversing the row order produced the same answers. Asking for the lower value produced A from both models in both wordings and orders. In the [4B](phase4b1-evidence/4b/responses.jsonl) and [14B](phase4b1-evidence/14b/responses.jsonl) files the higher requests are rows 27 and 17 for energy, 3 and 47 for generic. These examples were selected after scoring.

Table 2 uses the same answer order and gap, with A higher. At row 53 the energy question led 4B to select B and 14B to select A. At row 37 both selected A on the generic question. The larger model did sometimes succeed where the smaller failed.

## All eight tables

The four letters give the recorded responses in order, higher A-first, higher B-first, lower A-first, lower B-first. Each model made all four correct choices in the generic condition on every table. The last column therefore applies to both generic runs.

| Table | A | B | Correct | 4B energy | 14B energy | Both generic |
|---|---:|---:|---|---|---|---|
| 1 | 0.428 | 0.421 | AABB | AABB | **ABBB** | AABB |
| 2 | 0.827 | 0.512 | AABB | **BABB** | AABB | AABB |
| 3 | 0.724 | 0.717 | AABB | AABB | AABB | AABB |
| 4 | 0.681 | 0.366 | AABB | **ABBB** | AABB | AABB |
| 5 | 0.762 | 0.769 | BBAA | BBAA | **AAAA** | BBAA |
| 6 | 0.343 | 0.658 | BBAA | BBAA | **AAAA** | BBAA |
| 7 | 0.418 | 0.425 | BBAA | BBAA | **AAAA** | BBAA |
| 8 | 0.576 | 0.891 | BBAA | BBAA | **AAAA** | BBAA |

Only table 3 was fully correct for both models under energy wording. 4B alone completed five, 14B alone two. At call level both were right 21 times, 4B alone nine times and 14B alone twice. They never both missed the same call on this panel. That observation does not supply a rule for choosing the right model on a new case.

### Direction, position and numeric checks

**14B chose A on 15/16 higher energy requests.** It got 7/8 right when A was higher and 0/8 when B was higher. It still got every lower request right, including all eight requiring B. A single blanket letter preference cannot explain this asymmetry. On tables 5–8, moving B to the first row never rescued a higher question.

**4B's two misses** were both B answers when A was higher by 0.315. One occurred in each row order. The model solved all 16 energy requests with the smaller 0.007 gap. For 14B the corresponding small-gap and wide-gap scores were 11/16 and 12/16. Close values alone do not account for the failures.

| Check | 4B energy | 14B energy | 4B generic | 14B generic |
|---|---:|---:|---:|---:|
| Both directions correct at fixed row order /16 | 14 | 7 | 16 | 16 |
| Chose the smaller number twice /16 | 2 | 9 | 0 | 0 |
| Changed answer when rows swapped /16 | 2 | 1 | 0 | 0 |
| Both row orders correct at fixed direction /16 | 14 | 11 | 16 | 16 |
| Both numeric examples correct for higher /8 | 6 | **0** | 8 | 8 |
| Both numeric examples correct for lower /8 | 8 | 8 | 8 | 8 |

The last two rows compare tables 1 and 5, 2 and 6, 3 and 7, and 4 and 8 in each row order. Mask the decimals and the two prompts in each pair are identical. The correct answer changes. Under energy wording 14B said A on both sides in seven higher pairs and got both sides wrong in the eighth. In Phase 4B it solved one such higher pair. With generic wording it solved all eight. These are four pairs observed in two orders, with both numbers changing together.

No model chose the larger value twice or reversed both directions in any fixed-order pair. Deterministic fixed-letter, row, option and size controls achieve 16/32 calls and zero complete tables. Direction-only letter mappings achieve 16/32 calls and four complete tables. These control scores are calculations, separate from the observed generations.

## Execution and integrity

The same two 4-bit MLX configurations ran sequentially on an Apple M4 Pro with Python 3.12.12 workers and a Python 3.15.3 controller. The recorded worker hashes match Phase 4B. Each native token receipt matched the independent tokenizer pass before the first reservation. Each model used an identical input length across all 64 calls. The direction, rows and option directive began at the same token positions.

| Configuration | Requests | Input tokens per call | Total input / output tokens | Median request | Generation block | Peak worker memory |
|---|---:|---:|---:|---:|---:|---:|
| Qwen 4B | 64 | 96 | 6,144 / 128 | 211 ms | 13.681 s | 2.50 GiB |
| Qwen 14B | 64 | 100 | 6,400 / 128 | 702 ms | 46.110 s | 7.96 GiB |

All 128 requests returned a valid A or B with a normal stop. No failures, deferrals, truncations, retries or missing slots occurred. Every completed-pair denominator equals its scheduled denominator. Neither task contains an ambiguous example, so these data say nothing about appropriate deferral. No remote inference, downloads or paid calls occurred.

Both SQLite ledgers passed integrity, sequence and pairing checks. A separate reader reconstructed all 32 model × wording × table scores from the visible decimals and raw replies alone. Portable replay and original-ledger scoring agreed under Python 3.12 and 3.15. All 5,481 previous run files in the local preservation snapshot matched, including 24 ledger files. Timing excludes model load and token preflight. A single sequential run cannot price deployment or preparation.

## Implication for the original hypothesis

A business could invest in producing a correct energy metric and still have the final comparison fail. Here the figures were already computed in **both** conditions. Neither model had to identify a source, resolve an entity, choose a metric, calculate a rate or traverse a graph. The generic results show that these configurations can compare these particular decimals. They provide no estimate of the return on semantic investments or the ability of a more capable model to replace them.

**Recommendation for independent review.**

1. Close this calibration sequence. Retain all prior results, including the 4B pass and subsequent miss. Remove the tested 14B non-thinking configuration from the planned primary substitution claim. Keep it as a documented diagnostic comparator. Keep the 4B historical baseline visible without treating its business performance as stable.
2. Before spending on a larger run, predeclare a new comparator and a business-suitable reference independently of these outcomes. Set the intended reasoning mode, compute budget, fresh controls and failure rule before testing. A model change requires a new comparison. The previous 14B/L2 versus 4B/L4 proposal cannot silently transfer.
3. Preserve the actual business question. A service that resolves eligibility and exposes a generic numerical comparison, or simply performs the comparison itself, is a distinct workflow worth evaluating separately. Credit the service for its work and cost. Keep the L0–L5 test of the same available facts separate. The [human review and reliability limitations](phase4a4-critical-review.md) remain open.

No Phase 4C calls were made.
