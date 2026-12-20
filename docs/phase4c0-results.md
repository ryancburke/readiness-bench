# Phase 4C.0 · When “higher” gets the smaller number

**Hold Phase 4C.1.** Qwen3 4B solved five of eight business tables and Qwen3.5 9B solved one. Each needed seven. Both answered every generic question correctly on the same numbers. Keep 4B as the historical baseline. The new 9B configuration failed qualification for the proposed comparison.

The risk for the investment study is concrete. A business could supply perfectly calculated energy rates and still get the wrong line back. In this experiment, asking for the higher official energy intensity led 9B to select the smaller rate 11 times out of 16. The experiment cannot tell us whether better metadata, a metric catalogue or a graph would change those decisions.

[Frozen plan](phase4c0-plan.md) · [Paired scores](phase4c0-evidence/comparison.json) · [Independent count](phase4c0-evidence/independent.json) · [Offline replay](phase4c0-replay.md)

## The qualifying result

All **128 real local generations** completed on the same eight fresh synthetic tables. Each model saw both questions in both directions and both row orders. A complete table requires four correct responses within one wording. The frozen rule uses business wording alone.

| Configuration | Business tables | Business calls | Higher | Lower | Generic tables | Generic calls |
|---|---:|---:|---:|---:|---:|---:|
| [Qwen3 4B Instruct 2507](phase4c0-evidence/4b/score.json) | **5/8** | 28/32 | 13/16 | 15/16 | 8/8 | 32/32 |
| [Qwen3.5 9B, thinking off](phase4c0-evidence/9b/score.json) | **1/8** | 21/32 | 5/16 | 16/16 | 8/8 | 32/32 |

On business questions both models were right on 20 calls, only 4B on eight, only 9B on one, and neither on three. Table 8 was the only one both solved. Only 4B solved tables 1, 5, 6 and 7. Both missed at least one request on tables 2, 3 and 4.

Changing the whole presentation to generic recovered every miss with no losses. This added four correct calls and three complete tables for 4B, eleven calls and seven tables for 9B. Both went 16/16 in each generic direction. The difference in gains is 7/32, or 21.875 percentage points. **Both hit the ceiling**, so that contrast reproduces the initial gap exactly. It supplies no independent evidence of a larger benefit from simplification.

## A pair that distinguishes direction from a fixed letter

Tables 2 and 6 have the same absolute gap. Both list the options B, INSUFFICIENT, A. Replace just the rates and the higher line switches. Here are the higher requests in both row orders. Each two-letter entry shows the A-first answer followed by the B-first answer.

| Table | A | B | Correct | 4B business | 9B business | Both generic |
|---|---:|---:|---|---|---|---|
| 2 | 0.738 | 0.423 | AA | **BB** | **BB** | AA |
| 6 | 0.493 | 0.808 | BB | BB | **AA** | BB |

The business question asked “Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?” The generic question asked “Which listed item has the higher displayed numerical value (the measurement reported for the corresponding item below)?”

On these two tables 9B changed letters with the numbers, choosing the smaller line in all four higher requests. It also chose the smaller line in all four lower requests, correctly. Reversing row order did not fix the higher mistakes. A fixed A, B, first-row or first-option rule cannot account for this pair.

This example was selected after scoring. In the [4B](phase4c0-evidence/4b/responses.jsonl) and [9B](phase4c0-evidence/9b/responses.jsonl) recordings the business prompts are lines 6, 22, 56 and 58. Their generic counterparts are 57, 33, 40 and 60.

## All eight tables

Read each sequence in the order higher A-first, higher B-first, lower A-first, lower B-first. Bold marks an incomplete business table. Both models gave the correct sequence for every generic table.

| Table | A | B | Options | Correct and both generic | 4B business | 9B business |
|---|---:|---:|---|---|---|---|
| 1 | 0.589 | 0.582 | ABI | AABB | AABB | **BBBB** |
| 2 | 0.738 | 0.423 | BIA | AABB | **BBBB** | **BBBB** |
| 3 | 0.720 | 0.713 | IBA | AABB | **AAAB** | **ABBB** |
| 4 | 0.830 | 0.515 | AIB | AABB | **ABBB** | **BBBB** |
| 5 | 0.470 | 0.477 | ABI | BBAA | BBAA | **ABAA** |
| 6 | 0.493 | 0.808 | BIA | BBAA | BBAA | **AAAA** |
| 7 | 0.787 | 0.794 | IBA | BBAA | BBAA | **ABAA** |
| 8 | 0.316 | 0.631 | AIB | BBAA | BBAA | BBAA |

The single business call that 9B got right and 4B missed was table 3, lower, A-first. All three shared errors were higher questions with A correct. No model deferred. Every table has a unique answer, so appropriate abstention remains untested.

## Direction, labels and position

Correct business answers out of four in each cell are shown below. The target is the correct letter. A-first and B-first describe the data rows.

| Model and request | Target A, A-first | Target A, B-first | Target B, A-first | Target B, B-first |
|---|---:|---:|---:|---:|
| 4B higher | 3 | 2 | 4 | 4 |
| 4B lower | 4 | 4 | 3 | 4 |
| 9B higher | 1 | 0 | 1 | 3 |
| 9B lower | 4 | 4 | 4 | 4 |

For higher, 9B got 1/8 when A was correct and 4/8 when B was correct. It missed both targets under both row orders. For lower it got all eight of each label right. Among higher requests it got 4/8 when the winner appeared first versus 1/8 when second. The corresponding 4B split was 7/8 versus 6/8.

An **exploratory** breakdown by correct answer position in the option list gives 9B higher scores of 0/6, 2/4 and 3/6 for positions one through three. For 4B the scores are 5/6, 4/4 and 4/6. Each table has one option order. Gap, numbers and order are linked, and the two row orders repeat a table. These counts cannot isolate an option-position effect. The [archive tests](../tests/test_phase4c0_archive.py) reconstruct the splits from visible text.

| Paired check | 4B business | 9B business | Either generic |
|---|---:|---:|---:|
| Both directions correct with fixed rows /16 | 12 | 5 | 16 |
| Smaller choice in both directions /16 | 3 | 11 | 0 |
| Larger choice in both directions /16 | 1 | 0 | 0 |
| Changed answer when rows reversed /16 | 2 | 3 | 0 |
| Both row orders correct with fixed direction /16 | 13 | 9 | 16 |
| Both opposite winners correct for higher /8 | 5 | 0 | 8 |
| Both opposite winners correct for lower /8 | 7 | 8 | 8 |

The last two rows pair tables 1–4 with 5–8 in each row order. For higher, 9B answered B twice in four pairs, A twice in one, and missed both in three. It never solved both sides. For 4B the three unsolved higher pairs were B twice and the one unsolved lower pair was A twice. Both values change within each pair. The eight observations per direction come from four table pairs in two orders.

Small-gap versus wide-gap business scores were 15/16 versus 13/16 for 4B and 11/16 versus 10/16 for 9B. Errors persisted at a gap of 0.315 kWh/kg. All ten deterministic controls got 16/32 calls correct. The two direction-only letter mappings solved four tables, and the other eight controls solved zero. These are computed checks, separate from model results. The 9B result illustrates why the two measures matter. It beat 16/32 on calls yet completed fewer tables than a direction-only mapping.

## What this changes for the original hypothesis

The historical baseline scored 7/8 (30/32 calls) in [Phase 4B](phase4b-results.md), 6/8 (30/32) in [Phase 4B.1](phase4b1-results.md) and 5/8 (28/32) here. Keep the panels separate. The same model and worker faced different numbers. This sequence shows sensitivity to the panel and concentration of errors. It gives no evidence that the underlying model deteriorated over time. One corrected answer could no longer qualify 4B on this panel. At least two would have to change, on different tables.

The earlier non-thinking 14B also failed many higher questions. It favored A on 15/16 higher requests in Phase 4B.1. On this fresh panel 9B answered B on 11/16 higher requests. The shared directional difficulty warrants attention even though the detailed behavior differs. These are separate panels with different candidate configurations.

**What the evidence supports.** Changing the presentation of a two-rate comparison can materially change the final action. The direction, rates, option order and row order stayed fixed within each wording comparison, as did each model's input length and the positions of the direction, rows and output directive. The generic version also changes the entity names, definition, eligibility language, units, header and explicit reference to displayed numbers. The effect belongs to that bundle. Lower energy intensity might be interpreted as desirable, but the replies do not reveal a mechanism.

**What remains open.** No case varies preparation level, procedure, rule availability or cost. No second business decision is included. We cannot infer whether a more capable model needs less preparation, whether 9B is generally stronger, or how either system would use a governed catalogue or knowledge graph. Eight deliberately matched tables and their correlated variants give a screening result only. The model family, training, parameter count, architecture, tokenizer and runtime do not provide an independent capability scale.

### Recommendation for review

1. **Keep the hold.** Neither configuration qualified. Retain the 4B baseline and these failures. Avoid a search for a favorable panel or model. The generic task would remove the business context and both models are already at ceiling there.
2. **Review the task before selecting another model.** Have independent readers check the original and a semantically equivalent business phrasing on unseen examples, with the same metric, units, eligibility and uncertainty instruction. Include both directions and both row orders. Separate the question “which number is higher?” from “which outcome is preferable?” Preserve the original wording, and label any revision as a new condition. Independently vary option placement across numbers if its effect is to be measured.
3. **Keep the investment question identifiable.** For any separately approved future design, preserve direct decisions as an outcome. A separate measurement of extracted rates and a deterministic comparison could distinguish getting the numbers right from choosing the line. That measurement changes the output contract and must be treated as a distinct diagnostic. Test L2 versus L4 within model and wording on the same facts, and keep energy and investigation allocation separate. Use independently established capability evidence before interpreting a model-by-preparation difference. Neither these recordings nor a small gain alone establishes an acceptable replacement.

The [original protocol](../PROTOCOL.md) and the [proposed investment pilot](phase4c-proposal.md) remain unchanged. No Phase 4C.1 cases were selected or run.

## Local execution and integrity

The workers ran sequentially on an Apple M4 Pro with 24 GiB unified memory. Both used 4-bit MLX, greedy decoding, 32 output tokens maximum and no shared prompt history. The [4B](phase4c0-evidence/4b/run.json) worker used MLX LM 0.28.3 and the [9B](phase4c0-evidence/9b/run.json) worker 0.32.2, text only with thinking disabled. Both recorded Python 3.12.12 and the controller Python 3.15.3. We verified the new snapshot and isolated runtime locally. The workers denied network and private file access. No remote inference or paid service was used.

| Model | Input per call | Total input / output tokens | Median request | 95th percentile | Block elapsed | Peak worker memory |
|---|---:|---:|---:|---:|---:|---:|
| 4B | 96 | 6,144 / 128 | 210 ms | 220 ms | 13.594 s | 2.52 GiB |
| 9B | 103 | 6,592 / 128 | 340 ms | 344 ms | 23.862 s | 5.03 GiB |

Each of 128 slots returned a valid A or B with a normal stop and two reported output tokens. There were no retries, deferrals, invalid answers, errors, cutoffs or missing slots. Both SQLite ledgers passed integrity checks. The independent count using the displayed decimals matched every table, direction and decision. Earlier archives and the 5,516-file preservation snapshot were unchanged.

Timing excludes worker startup and preflight. It includes a 2.326 s first 9B request. The peak is the larger of worker resident high-water memory and MLX peak allocation. Total Mac memory usage was outside this measure. These short requests do not establish feasibility for long prompts. Different native templates, fixed block order, separate runtimes and unequal computation limit speed comparisons. No electricity, labor, maintenance or decision-loss costs were measured.
