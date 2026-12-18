# Phase 3B · Can a larger Qwen use less prepared data?

**This pilot leaves the investment question open.** On coded tables with
a key, 14B made 12 of 24 correct decisions. With explicit types and joins,
4B made 11 of 24. Switching configurations fixed five decisions and lost
four. Both scores were close to the 12/24 achieved by always choosing A.

The strongest warning came from changing **only the names of the lines**.
When the labels switched, 14B kept choosing the same physical line in
0/8 coded cases and 1/8 typed cases. Similar scores across views can
arise when a model struggles to solve the task in every format. In that
situation a flat score tells us little about how much preparation a
reliable system would need.

These are real local, greedy, 4-bit MLX results from Qwen3-4B-Instruct-2507
and Qwen3-14B with thinking disabled. The 4B [baseline](phase3b-baseline-results.md)
is unchanged. This comparison tests two specific configurations. It does
not isolate intelligence, evaluate frontier models or estimate the return
on a business investment.

[Design](phase3b-comparison-plan.md) · [Paired estimates](phase3b-evidence/comparison.json) ·
[Offline verification](phase3b-operations.md)

## The two tests of the hypothesis

1. **Who benefits more from preparation?** Without steps, 4B went
   from 13/24 to 11/24 with typed semantics. One site improved and three
   worsened. 14B went from 12/24 to 12/24, with one improvement and one
   loss. Subtracting the 14B gain from the 4B gain gives **−8.3 percentage
   points**, with a descriptive 95% interval of **−29.2 to +12.5**.
   A positive difference would indicate a larger gain for the smaller
   configuration. The observed difference points the other way and is
   too uncertain to settle the direction.
2. **Can 14B on coded tables substitute for 4B on typed data?** The
   estimated difference was **+4.2 points** with an interval of
   **−20.8 to +29.2**. Seven sites were right under both, eight wrong
   under both, five right only with 14B and four right only with 4B.
   A one-site net advantage cannot establish equivalence. There was no
   agreed accuracy minimum, risk ceiling or acceptable shortfall.

The original procedural-guidance comparison also remains open. Over
the coded and descriptive tables together, 4B changed from 25/48 to
23/48 with steps. For 14B it was 22/48 either way. The difference in
gains was **−4.2 points** (−27.1 to +16.7). These are two views of
each of 24 sites. There was ample room to improve in every condition.

![Paired changes with their exploratory 95% intervals. All seven intervals include zero.](phase3b-contrasts.svg)

Each interval uses 2,000 whole-site percentile bootstrap draws with seed
23002. Each draw keeps both models and every view together, resampling
12 sites per policy stratum. None of the 15 prespecified estimates had
constant resamples. Intervals describe sensitivity to these sites under
this sampling scheme. They do not measure variation across task families,
prompt templates, training runs or deployment populations.

## What changed in the experiment

At each of 24 new synthetic factories, the model chooses the line with
the higher energy intensity. Two meters change lines during the month.
The model must link each reading to a run, find the applicable assignment
by date, apply the local changeover rule and compare total kWh divided by
total kg. The action is A, B or INSUFFICIENT. The
[worked example](phase3b-example.md) shows the four versions of one site.

- R0 has coded column names and a complete key. R1 has descriptive
  names. R2 makes types and relationships explicit. R3 expresses the
  same facts as graph nodes and edges in text.
- Even R0 documents the units, status codes, join keys and interval
  boundaries. This tests how to present existing knowledge. It leaves
  open the value of discovering and documenting that knowledge in the
  first place.
- The 192 main decisions per model cross four representations and two
  guidance levels at each site. Both levels specify the metric and local
  rule. The procedure adds a sequence of operations.
- Each cell balances the winning label and first evidence group across
  all six answer orders. The 48 additional presentation checks and 48
  hidden-policy checks per model stay outside the main scores.
- The assignments, eligibility facts and amounts are synthetic. The
  24 sites come from one task template. Accuracy counts all scheduled
  actions. One site remains one sampling unit across both models and
  every presentation.

The [frozen design](phase3b-comparison-plan.md) and [analysis](../readiness_bench/comparison/analysis.py)
were in commits `b1cffd2` and `2010332` before the panel runs. This was
an internal exploratory study. Independent human review is pending.

## Every supplied-policy condition

| Data view | 4B goal | 14B goal | 4B with steps | 14B with steps | Mean goal tokens, 4B / 14B |
|---|---:|---:|---:|---:|---:|
| R0 · coded tables and key | 13/24 | 12/24 | 11/24 | 10/24 | 392 / 396 |
| R1 · descriptive fields | 12/24 | 10/24 | 12/24 | 12/24 | 359 / 363 |
| R2 · typed relations | 11/24 | 12/24 | 11/24 | 12/24 | 410 / 414 |
| R3 · graph in text | 11/24 | 11/24 | 12/24 | 11/24 | 504 / 508 |
| **Total** | **47/96** | **45/96** | **46/96** | **45/96** | |

Across the eight cells, 4B scored **93/192 (48.4%)** and 14B scored
**90/192 (46.9%)**. On the same decisions, 60 were right for both,
33 only for 4B, 30 only for 14B and 69 for neither. Neither model abstained
on the main panel. The totals describe performance across the chosen
mix of conditions and do not increase the sample beyond 24 sites.

On sites where both admissible policies agreed on the winner, 4B scored
52/96 and 14B scored 47/96. On sites where the winner depended on the
policy, the corresponding counts were 41/96 and 43/96. Each model saw
the governing rule throughout this part of the study.

### Which decisions changed?

Counts are paired within site, per 24 decisions. A gain means a wrong
decision became correct. A loss is the reverse. Representation changes
use the goal-only condition.

| Change | 4B gains / losses | 14B gains / losses | 4B net points | 14B net points |
|---|---:|---:|---:|---:|
| R0 to R1 | 0 / 1 | 0 / 2 | −4.2 | −8.3 |
| R0 to R2 | 1 / 3 | 1 / 1 | −8.3 | 0.0 |
| R2 to R3 | 4 / 4 | 0 / 1 | 0.0 | −4.2 |
| Add steps at R0 | 3 / 5 | 0 / 2 | −8.3 | −8.3 |
| Add steps at R1 | 3 / 3 | 2 / 0 | 0.0 | +8.3 |
| Add steps at R2 | 1 / 1 | 0 / 0 | 0.0 | 0.0 |
| Add steps at R3 | 3 / 2 | 1 / 1 | +4.2 | 0.0 |

The 4B graph and typed versions had the same goal-only score, yet
eight of the 24 decisions changed. Accuracy alone hides that instability.
The views also differ in length, notation and wording.
Steps added 39 tokens in every view. No length-matched control was run.
R3 conveys a graph through text. A deployed knowledge graph with retrieval,
traversal, inference or query execution could perform differently.

## What counterbalancing revealed

The correct answer was A exactly 96 times and B exactly 96 times on
the main panel. The 14B model chose A **158/192** times, getting
**76/96** A-targets and **14/96** B-targets right. The 4B model chose
A **121/192** times, getting **59/96** A-targets and **34/96** B-targets
right. Counterbalancing made the preference visible and limited the
benefit of a fixed letter. It did not make individual answers reliable.

| Goal-only responses across all four views | 4B | 14B |
|---|---:|---:|
| Chose A | 67/96 | 77/96 |
| Chose the first line in the evidence | 69/96 | 45/96 |
| Chose the first option in the answer list | 40/96 | 36/96 |

A further descriptive breakdown by listed order illustrates why one
fixed order can mislead. Each order below covers four sites seen in
four views. I stands for INSUFFICIENT. These columns involve different
sites, so use the within-site swaps below to assess order sensitivity.

| Times A was chosen, out of 16 | A B I | A I B | I A B | B A I | B I A | I B A |
|---|---:|---:|---:|---:|---:|---:|
| 4B | 16 | 14 | 9 | 9 | 13 | 6 |
| 14B | 16 | 16 | 16 | 16 | 12 | 1 |

### Changing one feature on the same eight sites

For example, at site 7 the rule includes all changeovers. In the coded
view, line A uses 189 kWh for 161 kg (1.17 kWh/kg). Line B uses 118 kWh
for 146 kg (0.81 kWh/kg). Both models chose A. Exchanging only the line
names made B the correct label, yet both models still chose A. In a
separate check, keeping the original names and moving B ahead of A in
the answer list made 14B switch to B. The arithmetic stayed the same.
See rows 18, 147 and 40 respectively in the [4B](phase3b-evidence/4b/responses.jsonl)
and [14B](phase3b-evidence/14b/responses.jsonl) archives.

Each variant changes one aspect of the base prompt, leaving the facts
and physical winner intact. The first table shows how often a model
kept its original physical choice, including cases where that choice
was wrong. Entity swaps are mapped back before comparing. All pairs
were valid choices between two lines.

| Change | 4B R0 | 4B R2 | 14B R0 | 14B R2 |
|---|---:|---:|---:|---:|
| Exchange the two line labels | 3/8 | 2/8 | 0/8 | 1/8 |
| Exchange A and B in the answer list | 8/8 | 3/8 | 5/8 | 6/8 |
| Reverse the two assignment groups | 5/8 | 6/8 | 8/8 | 7/8 |

The next table uses only those eight sites throughout. The final column
is the 4B preparation gain minus the 14B gain, in percentage points.

| Presentation | 4B correct R0 → R2 | 14B correct R0 → R2 | Difference in gains |
|---|---:|---:|---:|
| Base | 4 → 4 | 3 → 3 | 0 |
| Line labels exchanged | 5 → 6 | 5 → 4 | +25 |
| Answer list reordered | 4 → 5 | 2 → 3 | 0 |
| Assignment groups reversed | 3 → 2 | 3 → 4 | −25 |

The [prespecified sign check](phase3b-evidence/comparison.json) uses the
matched base estimate. That estimate is zero, so no change can count
as a strict reversal from it. The two opposite values among variants
still matter. The apparent direction can depend on presentation, and
one decision here changes a gain by 12.5 points.

Programmed controls put these scores in context. A fixed letter or the
first evidence line gets 12/24 in each main cell. The first answer option
gets 8/24. Using the first assignment for the whole month or choosing the
smallest eligible mass gets 15/24. Always including changeovers, always
excluding them, or taking the larger eligible kWh total gets 18/24.
Some of these shortcuts still require joins and arithmetic. Their scores
are deterministic checks on task design. They cannot reveal which rule,
if any, a model used.

## Missing policy and abstention

For 12 sites the same line wins under either possible policy. The other
12 require INSUFFICIENT because a missing fact changes the answer. Both
views repeat these sites. Hidden prompts use separate balanced assignments
of line labels and option orders, so a supplied-versus-hidden comparison
would also change presentation.

| Missing-policy outcome | 4B R0 | 4B R2 | 14B R0 | 14B R2 |
|---|---:|---:|---:|---:|
| Correct choice when the winner is stable | 6/12 | 7/12 | 4/12 | 6/12 |
| Unnecessary abstention when stable | 0/12 | 0/12 | 4/12 | 0/12 |
| Correct abstention when the winner depends on policy | 0/12 | 0/12 | 6/12 | 0/12 |
| Unsupported choice when the winner depends on policy | 12/12 | 12/12 | 6/12 | 12/12 |

14B abstained ten times, all on the coded view. Six were warranted and
four gave up a solvable decision. All six warranted abstentions became
unsupported choices under R2 on the same sites. Across the two views,
14B made **18/24** unsupported choices and 4B made **24/24**. Those are
24 presentations of 12 ambiguous sites. A model cannot recover an
unrecorded policy when two different winners fit the same observations.
The operational options are to obtain the rule or defer the choice.

## What the smaller controls showed

The 14B run repeated the exact 60 calibration prompts and 12 depot
label swaps from the archived [4B calibration](phase3a1-results.md)
and [4B swaps](phase3b-swap-results.md). Each calibration arm reused
the same 12 cases. All replies in both sets of controls were valid and
stopped naturally.

| Check | 4B | 14B |
|---|---:|---:|
| Correct with the label instruction first, caps 128 and 32 | 9/12 at each cap | 8/12 at each cap |
| Correct with the instruction last, caps 128 and 32 | 7/12 at each cap | 8/12 at each cap |
| Correct with JSON, cap 32 | 7/12 | 8/12 |
| Exact copies, frozen last-32 arm | 3/3 | 3/3 |
| Direct comparisons, last-32 | 2/3 | 3/3 |
| Shipping ratios, last-32 | 2/6 | 2/6 |
| Correct across both depot labelings | 3/12 | 3/12 |
| Same physical depot in both decisive presentations | 1/4 | 3/4 |
| Both presentations correct among decisive pairs | 0/4 | 0/4 |
| Unsupported choices on ambiguous depot cases | 4/4 | 2/4 |

Both models passed the last-32 interface screen. Both reached the
prespecified warning level for low shipping accuracy. The 4B label-swap
review flag remains. The 14B model cleared the three-pair consistency
threshold, yet all three consistent decisions picked the wrong depot
twice. It abstained twice on one ambiguous pair. Consistency alone
cannot establish that a model performed the calculation.

[14B control receipts](phase3b-evidence/interface/run.json) ·
[raw replies](phase3b-evidence/interface/responses.jsonl) ·
[scored checks](phase3b-evidence/interface/score.json)

## Local runtime and verification

| Matched 288-call panel per model | 4B | 14B |
|---|---:|---:|
| Total input tokens including template | 122,332 | 123,484 |
| Generated tokens including stops | 576 | 596 |
| Elapsed time after setup and preflight | 175.68 s | 570.28 s |
| Median call latency | 583 ms | 1,869 ms |
| Peak reported worker memory | 2.84 GiB | 8.39 GiB |

The larger model took **3.25 times as long** on this Mac for the matched
panel. Its 72 earlier controls took a separate 60.52 seconds. Timing
depends on the test machine and block order. The experiment measured
neither electricity consumption nor the cost of preparing or maintaining
data. There is no monetary break-even estimate.

- The 4B panel was read from its original archive. The two new blocks
  contain exactly 72 and 288 local generations, with no retries, missing
  slots, invalid responses, timeouts or output caps reached.
- The [14B snapshot](../readiness_bench/comparison/model-14b.json) was
  verified against the pinned revision. Both configurations used the
  same Apple M4 Pro, MLX environment, seed 31001, greedy decoding,
  individual fresh messages and a 2,048-token context. Worker network
  and file restrictions passed. Neither worker received scoring data.
- The paired user prompts, order, hashes and output limits match. The
  14B non-thinking template adds four input tokens per call. Checkpoint
  training and chat formatting differ. The two models have no independent
  capability ranking here.
- The raw SQLite records, response hashes, chat token IDs and generated
  token counts matched the receipts. A separate [prompt parser](../tests/test_comparison_evidence.py)
  reconstructed all 288 targets from visible tables or graph text.
  Recalculating every contrast and interval from the raw actions and
  those targets agreed with the frozen analysis. Python 3.12 and 3.15
  gave byte-identical comparison output.
- [4B receipts](phase3b-evidence/4b/run.json) · [4B replies](phase3b-evidence/4b/responses.jsonl)
  · [4B scores](phase3b-evidence/4b/score.json) · [14B receipts](phase3b-evidence/14b/run.json)
  · [14B replies](phase3b-evidence/14b/responses.jsonl) · [14B scores](phase3b-evidence/14b/score.json)

### Replay without weights

From the repository root, choose a fresh output directory. The commands
regenerate the synthetic sites, verify all three archives and recompute
the [paired results](phase3b-evidence/comparison.json). See the
[runbook](phase3b-operations.md) for individual block checks.

```sh
python3 -m unittest -v
python3 -m readiness_bench.comparison create runs/review-3b-paired
python3 -m readiness_bench.comparison compare runs/review-3b-paired docs/phase3b-evidence
```

## What would make the next study informative?

First complete blinded human checks on the calculation, wording and
warranted abstentions. Use a fresh diagnostic set to separate reading
coded fields, joining a meter by date, applying a policy, calculating
totals and comparing two supplied ratios. Check physical choices under
label and order changes at each step. This would help distinguish a
failure to use the schema from a failure to compute or report the action.

Then select new, held-out templates and models with an independent measure
of capability. Fix decision-quality and unsupported-choice limits, acceptable
substitution margins and a cost model before observing results. Compare
fact-equivalent presentations with length controls. Evaluate the value of
new business knowledge, graph retrieval and executable calculations as
distinct interventions. This keeps the original question about minimum
sufficient investment testable. No further inference is part of this run.
