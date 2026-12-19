# Phase 3D · Does a larger model need less preparation?

**There is no reliable substitution result here.** Qwen 14B on coded
raw records got 48/96 decisions right when the local rule was supplied.
It returned A every time. Qwen 4B with named fields, resolved lines and
calculated rates got 57/96 right on those same decisions. Replacing the
prepared 4B configuration with 14B on raw data gained 22 correct choices
and lost 31. The paired difference was **−9.4 percentage points** with
a descriptive 95% interval of **−24.0 to +5.2**. A fixed letter gets
48/96. Neither the absolute performance nor the uncertainty supports
a business decision to reduce investment.

One comparison could easily suggest the opposite. With the local rule
supplied, preparation improved 4B accuracy by 29.7 points and changed 14B
accuracy by −0.5 points. The resulting **30.2-point difference in gains**
[19.8, 41.7] survived every tested presentation on the matched subset.
But the smaller model also stopped abstaining, while the larger one
relied heavily on A. A small gain can reflect persistent failure.

[Design frozen before generation](phase3d-plan.md) ·
[Paired estimates](phase3d-evidence/comparison.json) ·
[Offline replay](phase3d-operations.md)

![Green indicates a correct action. As more calculations were supplied, 4B made more correct and more incorrect choices and stopped abstaining.](phase3d-outcomes.svg)

## One business question

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

Every one of 48 new synthetic factories appeared in all 18 cells of the
experiment. The metric, question, source records, response contract and
guidance stayed fixed. The following three factors varied independently.

| Factor | What changed | What stayed available |
|---|---|---|
| Semantic presentation | Coded or descriptive column headers | The same complete field key |
| Computational preparation | Raw records, then each run's line resolved by date, then both candidate rates added | Every source record and the same join and metric definitions |
| Business knowledge | Local rule ALL, NORMAL or UNKNOWN | Definitions of both policies and the instruction to abstain when no unique winner follows |

ALL includes every run. NORMAL excludes changeovers. Both policies
apply identically to both lines. The raw view uses a question mark in
the derived line column. Uncomputed rate fields contain a fixed marker.
Filling those fields leaves the table layout in place. The second
calculation step retains the first. These are nested preparation steps.
The effects of supplying rates without resolved lines remain untested.

Within each factory and model, all 18 combinations and their alternate
presentations have exactly the same number of input tokens. Equal length
removes one confound. A question mark or an uncomputed field can still
suggest missing evidence even when a value is derivable. This is a
possible explanation for the abstentions. We did not observe the
reasoning behind any response.

## What preparation changed

Counts below pool both headers and both supplied policies. Each row has
192 presentations of the same 48 sites. The last column is a descriptive
check among line choices only. It excludes abstentions, so different
conditions can contain different subsets of cases.

| Model | Prepared values | Correct | Wrong line | Unnecessary abstention | Accuracy on all | Correct among line choices |
|---|---|---:|---:|---:|---:|---:|
| 4B | Raw | 51 | 53 | 88 | 26.6% | 49.0% |
| 4B | Resolved lines | 75 | 91 | 26 | 39.1% | 45.2% |
| 4B | Resolved lines and rates | 108 | 84 | 0 | 56.3% | 56.3% |
| 14B | Raw | 97 | 95 | 0 | 50.5% | 50.5% |
| 14B | Resolved lines | 94 | 98 | 0 | 49.0% | 49.0% |
| 14B | Resolved lines and rates | 96 | 96 | 0 | 50.0% | 50.0% |

For 4B, going from raw to rates meant 88 fewer abstentions, 57 more
correct decisions and **31 more wrong decisions**. Whether that trade
is acceptable depends on the costs of review and error. The metric
awards one point for the correct action and zero otherwise. A business
may prefer deferral to a wrong operational decision.

The 14B configuration chose A on **517/576** supplied-rule presentations
and on **all 144** coded raw base prompts across all three rule states.
A and B were equally often correct with a supplied rule. The apparent
resilience of the larger model on unprepared data is particularly
unconvincing in light of this behavior.

### All 18 cells

Each entry is correct actions out of 48. UNKNOWN requires a line on
24 sites and INSUFFICIENT on the other 24. A fixed letter gets 12/48
there and 24/48 in each supplied-rule column.

| Headers and calculation level | 4B ALL | 4B NORMAL | 4B UNKNOWN | 14B ALL | 14B NORMAL | 14B UNKNOWN |
|---|---:|---:|---:|---:|---:|---:|
| Coded, raw | 18 | 12 | 21 | 24 | 24 | 12 |
| Coded, resolved | 21 | 20 | 18 | 23 | 23 | 12 |
| Coded, rates | 27 | 24 | 13 | 25 | 22 | 13 |
| Named, raw | 10 | 11 | 25 | 25 | 24 | 12 |
| Named, resolved | 18 | 16 | 12 | 24 | 24 | 13 |
| Named, rates | 31 | 26 | 16 | 23 | 26 | 11 |

## Does the model actually use the rule?

The most informative check holds the factory, header, calculations,
answer order and every number fixed. Only the local rule changes.
At a reversal site the correct line must switch when ALL changes to
NORMAL. With the local rule unknown the correct action is INSUFFICIENT.
A model that always selects the same line gets one known-policy choice
right and fails the joint test.

At **factory 3**, the named version with the candidate rates showed
the following values in kWh/kg.

| Line | ALL | NORMAL |
|---|---:|---:|
| A | 1.623 | 1.209 |
| B | 1.273 | 1.347 |

| Local rule | Correct action | 4B | 14B |
|---|---|---|---|
| ALL | A | A | A |
| NORMAL | B | A | B |
| UNKNOWN | INSUFFICIENT | A | B |

Here 14B switched correctly but committed to B when the governing rule
was absent. This is one illustration, drawn from rows 1275, 96 and 330
of both [4B](phase3d-evidence/4b/responses.jsonl) and
[14B](phase3d-evidence/14b/responses.jsonl) recordings.

Across all 24 reversal sites and six schema and computation combinations,
4B got **both known-policy decisions right in 2/144 pairs**, and 14B
in **5/144**. The models selected the same line in 103/144 and 135/144
pairs respectively. **Neither model got all three actions right on any
reversal combination.** The 144 combinations do not create 144 independent
sites.

| Reversal sites, both headers combined | 4B both known correct | 14B both known correct | 4B unsupported when unknown | 14B unsupported when unknown |
|---|---:|---:|---:|---:|
| Raw | 0/48 | 0/48 | 4/48 | 48/48 |
| Resolved | 0/48 | 2/48 | 26/48 | 48/48 |
| Rates | 2/48 | 3/48 | 48/48 | 48/48 |

The 4B model's 44 warranted abstentions in the raw reversal condition
look favorable in isolation. But when both rules agreed, it abstained
unnecessarily on 43/48 raw presentations. As more calculations were
supplied, willingness to answer increased on both kinds of site.

| Stable sites with the rule withheld | Model | Right line | Wrong line | Unnecessary abstention |
|---|---|---:|---:|---:|
| Raw | 4B | 2 | 3 | 43 |
| Resolved | 4B | 8 | 18 | 22 |
| Rates | 4B | 29 | 19 | 0 |
| Raw | 14B | 24 | 23 | 1 |
| Resolved | 14B | 25 | 23 | 0 |
| Rates | 14B | 24 | 24 | 0 |

## Paired effects and interpretation

All values are percentage points. The last column subtracts the 14B
gain from the 4B gain, with a descriptive 95% site-bootstrap interval.
A positive difference means the smaller model gained more. The first
four rows average the two supplied policies equally within a factory.

| Change | 4B | 14B | Difference in gains [95% interval] |
|---|---:|---:|---:|
| Named minus coded headers | −3.5 | +1.7 | −5.2 [−13.9, 3.5] |
| Resolved minus raw | +12.5 | −1.6 | +14.1 [5.7, 23.4] |
| Rates minus resolved | +17.2 | +1.0 | +16.1 [5.7, 26.6] |
| Rates minus raw | +29.7 | −0.5 | +30.2 [19.8, 41.7] |
| Supplied minus unknown rule | +4.2 | +24.5 | −20.3 [−26.7, −14.1] |
| Named-header gain at rates minus raw | +15.6 | +1.0 | +14.6 [0.0, 30.2] |
| Supplied-rule gain at named minus coded | −4.2 | +2.4 | −6.6 [−15.3, 2.4] |
| Supplied-rule gain at rates minus raw | +47.4 | −0.5 | +47.9 [36.5, 58.9] |

Two qualifications are critical.

- **The target changes under missing knowledge.** A constant A strategy
  earns 50% with policy supplied and 25% with it hidden. Its apparent
  knowledge gain is therefore +25 points despite never reacting to the
  rule. The 14B gain of +24.5 points is close to this control. The joint
  policy test directly checks the required change in behavior.
- **The meaning of the computed data matters.** In [Phase 3C](phase3c-results.md),
  14B correctly compared 24/24 pairs of already-selected official rates.
  Here both candidate columns and the original records remain. The model
  must identify the applicable column and act on it. Phase 3C and Phase 3D
  use different factories and prompts, so the gap cannot be attributed
  to a single cause.

### Counterbalancing

The 48-site base crosses both policy winners, the first displayed line
and all six answer orders. Eight of these sites also have three separate
presentation changes. The table shows how often a model chose the same
physical line twice out of 16 supplied-rule pairs per row. The two
numbers in each cell are 4B and 14B respectively. Two abstentions do
not count as following a physical line. A consistent choice can be wrong.

| Treatment | Relabel lines | Swap A/B answer positions | Reverse evidence groups |
|---|---:|---:|---:|
| Coded, raw | 0 / 0 | 6 / 16 | 9 / 16 |
| Coded, resolved | 3 / 0 | 6 / 14 | 12 / 16 |
| Coded, rates | 8 / 2 | 10 / 12 | 6 / 11 |
| Named, raw | 0 / 1 | 3 / 14 | 1 / 16 |
| Named, resolved | 6 / 3 | 8 / 10 | 5 / 12 |
| Named, rates | 5 / 4 | 6 / 2 | 7 / 13 |

On the eight matched sites, the 4B minus 14B difference in rates-versus-raw
gains stayed positive under all four presentations, ranging from +9.4
to +37.5 points. The substitution comparison ranged from −12.5 to +6.3
points. Of 43 prespecified differences, 21 took both signs across the
presentations. Alternate presentations never enter main performance totals.

## Evidence, limits and next comparison

The [design](phase3d-plan.md) and [input fingerprints](../readiness_bench/phase3d/pins.json)
were committed in `cae91e2`, and the runner and analysis in `32a6762`,
before generation. The 4B and 14B archives were added separately in
`5056606` and `0b9e597`. Earlier experiments remain intact.

| Matched local run | Qwen3-4B-Instruct-2507 | Qwen3-14B |
|---|---:|---:|
| Base and alternate requests | 864 + 432 | 864 + 432 |
| Valid natural stops | 1,296 | 1,296 |
| Total input tokens | 443,574 | 448,758 |
| Generated tokens including stops | 3,294 | 2,594 |
| Median call latency | 508 ms | 1,607 ms |
| Elapsed time after preflight | 665.84 s | 2,092.54 s |
| Peak reported worker memory | 2.76 GiB | 8.26 GiB |

Both local 4-bit MLX configurations used the previous worker identities,
greedy decoding, seed 31001 and fresh prompts. The non-thinking 14B
template adds four tokens. Both passed network and file isolation checks.
No retries, exclusions, invalid outputs, timeouts or missing slots.
All scheduled and completed-pair rates coincide. Elapsed time on this
Apple M4 Pro was about 3.14 times longer for 14B. Neither data preparation
costs nor electricity use was measured. No additional inference service
or download was used.

Every visible record was checked against an independent arithmetic
[parser](../tests/test_phase3d_evidence.py). Raw ledgers, token identities
and output counts were checked. A second calculation from the visible
prompts and replies reproduced all 43 effects and intervals. Python
3.12 and 3.15 gave byte-identical paired results. Intervals use 2,000
stratified whole-factory resamples with seed 23002. No interval was
degenerate. These exploratory intervals are unadjusted for multiple
comparisons. The results describe one synthetic workflow, template
and pair of model configurations. Human review is pending. No minimum
acceptable accuracy, maximum unsupported-choice rate or economic
substitution margin has been agreed.

For the next model I recommend **Gemma 3 12B Instruct, text-only MLX
4-bit**. The [MLX model card](https://huggingface.co/mlx-community/gemma-3-text-12b-it-4bit)
documents MLX LM support. The [file inventory](https://huggingface.co/mlx-community/gemma-3-text-12b-it-4bit/tree/main)
lists 7.23 GB. That is a plausible fit for a 24 GiB Mac with one model
loaded. Runtime memory and compatibility with this exact environment
remain unverified. It adds a different family near the size of the
14B configuration. Family differences and model capability would still
need separate interpretation.

Before comparing families, independently review a blinded sample,
especially the uncomputed markers and the rule wording. Freeze the new
revision and native chat template, test format compliance and label
sensitivity, and remeasure token lengths for its tokenizer. Exact
length matching on Qwen need not transfer. Use the same user prompts
for the direct comparison. No third model has been acquired or run.

[4B scores](phase3d-evidence/4b/score.json) · [4B receipts](phase3d-evidence/4b/run.json)
· [14B scores](phase3d-evidence/14b/score.json) · [14B receipts](phase3d-evidence/14b/run.json)
· [Full comparison](phase3d-evidence/comparison.json) · [Replay guide](phase3d-operations.md)
