# Phase 4C.2 · Review of the offline milestone

**Recommend integrating the offline work before the first technical pilot. Keep generation on hold.** The [lock](phase4c2-lock.md) defines a defensible exploratory comparison of presentations. The [decision](phase4c2-evidence/decision.json) continues to prohibit both preflight and benchmark generation. This review adds no treatments, thresholds, permissions, model answers or human evidence.

## What should merge together?

At the start of review, local `main` was the Phase 4A.3 merge `c3bbb11`. The 4C.2 tip `ba54f13` was 34 commits ahead with no divergence. Its history already contained 4A.4, 4B, 4B.1, the 4B.1 closure, 4C.0, 4C.1 and 4C.1a. Across those 208 files, 207 were additions and README was the only pre-existing file modified. The subsequent review belongs on this same branch.

Integrate the tip once, preserving the original commits. A fast-forward works locally on that ancestry. A merge commit can also preserve the locks. Squashing or rebasing could lose the exact commit identities cited as evidence of what was decided before generation. Keep the failed calibrations and both installation flags in the record. The next worker implementation deserves its own change after review.

This is an offline ancestry check. No remote state was queried. Before integrating remotely, check the current base and required review status. The historical tip contains a skip-CI marker, and the existing [workflow](../.github/workflows/tests.yml) allows just five minutes for a job including tests and several additional rebuilds. All 361 tests passed locally in 343 seconds on this review. A clean export also reproduced the archived 4B, 4B.1 and 4C.0 scores and the frozen 4C.2 package. Local verification cannot establish that hosted checks pass or that this budget is sufficient. No workflow settings were changed.

## Scientific review

The [additional audit](../tests/phase4c2_review_audit.py) and [results](phase4c2-review.json) are post-freeze diagnostics. They concern the same exposed 12 factories and 12 portfolios. Keep the original denominator and the zero-call decision.

### Identical records, different emphasis

For all 264 unit-states, the L2 and L4 versions have identical data rows, return options, business question, references and possible worlds. The alternate phrasing changes only the question line. The four versions yield 1,056 ordinary direct prompts per configuration. Order mirrors are additional trials.

L4 explicitly writes out paths and repeats a metric formula or summary. For each configuration and task the change also moves every record start and output instruction by the same number of tokens. The energy shifts are +6 for Qwen3 4B, Qwen3 14B and Gemma, and +5 for Qwen3.5 9B. Allocation shifts are +2, +2, +1 and 0 respectively. A regression within these cells cannot isolate the effect of this movement from the presentation change. The 9B allocation contrast has equal lengths. It still bundles multiple changes in emphasis. Report each comparison as a presentation effect under fixed guidance.

### A remaining position cue

All three certification switches end at the middle answer. The factory numbers below refer to the private coordinator material. Keep this page away from blinded readers.

| Factory | Rule | Correct decision | Correct position before and after |
|---|---|---|---|
| 17 | ALL | B → A | 3 → 2 |
| 20 | NORMAL | B → A | 3 → 2 |
| 31 | ALL | A → B | 1 → 2 |

Choosing the middle answer gets 3/3 of the changed **late sides** right but 0/3 complete pairs and only 8/21 stable late sides right. This is precisely why paired success and the basis and amount probes matter. Option positions match between L2 and L4, so a fixed preference alone cannot create a paired preparation gain. A preference that changes with presentation could still influence these three outcomes. No direct energy option-order intervention separates those explanations.

There is also a limitation to the verified-figure control. Reversing three choices keeps the middle fixed. At original candidate order the target moves in only 16 of 24 energy comparisons per configuration. Four factories, each presented twice, keep the same target position. In allocation it moves in all 24 prepared-figure and 96 Site comparisons. Preserve all trials. Describe the intervention as reversing the list, and show moved and stationary targets separately as a sensitivity check. The prepared-figure task cannot settle direct energy behaviour.

### Can the scorer detect a real difference?

The original mock responder behaves identically on identical texts across systems. That cannot exercise a nonzero difference between configurations. The new evaluator-only fixture assigns different, deterministic error masks to each anonymous arm. A second calculation works from the masks and independently rebuilds the two six-unit sampling blocks, the 2,000 paired draws and interval ranks. It matches all **200 estimates and corresponding intervals**.

| Quantity | Matches |
|---|---:|
| Original accuracy cells | 64/64 |
| Within-configuration L4 minus L2 | 32/32 |
| Baseline gain minus comparator gain | 24/24 |
| Comparator L2 minus baseline L4 | 24/24 |
| Gain in both sides correct on the seven retained evidence comparisons | 56/56 |

This checks arithmetic under intentionally unequal performance. Neither the masks nor the original scripted replies are model results. Even a small measured L4 gain would leave open headroom, failure at both levels and the [known structural shortcuts](phase4c1a-critical-review.md). The design cannot establish a capacity ranking or a business case for reducing investment in a catalogue or graph.

## Is the proposed technical preflight ready?

**Review the plan before any generation.** The [proposal](phase4c2-preflight.md) covers the right workload counts. Four of the 32 engineering requests per configuration intentionally stress the cap. That leaves 28 ordinary probes, with only four observations each for short decisions and authority responses. The slowest of four cycle means plus 20% is a planning choice. It does not bound the tail of a three-hour workload. With 300 seconds of block overhead the allowed weighted mean drops from 4.360 to 4.215 seconds. At 600 seconds it drops to 4.070.

An important distinction is the probability of finishing. A business length finish stops the entire study. Under a hypothetical independent constant per-request stopping probability p, the chance of finishing is (1 − p) raised to 8,256.

| Hypothetical stopping frequency | Chance of completing every request |
|---|---:|
| 1 per million | 99.18% |
| 1 per 100,000 | 92.08% |
| 1 per 10,000 | 43.80% |
| 1 per 1,000 | 0.026% |

These are arithmetic illustrations. Actual risks are unknown and may cluster by model, thermal conditions or prompt type. A clean engineering run cannot establish a rare stopping rate. Retain the no-retry rule. Decide in advance whether the possibility of a preserved but incomplete study is acceptable.

Before considering approval, settle three details in the separately versioned engineering plan.

1. Specify the exact disjoint texts, order and length acceptance checks for each workload. Distinguish observing a natural stop beyond 32 tokens from deliberately reaching the 96-token cap. Never replace a probe that misses its intended range.
2. Bind native worker code, file and device identities, template and token parity, network and file isolation, monotonic timing and memory telemetry. Include the cost of committing reservations in the time budget. The current mock journal regenerates expected events and accepts exact prefixes. It is intentionally unsuitable for importing real replies.
3. Specify how to handle a passing mean projection alongside adverse sustained slowdown or a failing stress sensitivity. I recommend an inconclusive result and another review. This is a proposed interpretation and has not been added to the frozen decision rule.

The existing [human review](phase4c2-replay.md) remains open with zero returns at review time. Two independent readings per version are the aim. Check whether readers understand objective, authority, uncertainty and deferral. Preserve dissent and avoid using label agreement alone, particularly on the all-B supplemental energy items. A technical review by the implementation author is not independent human validation.

## Reproduce

After [rebuilding the panel](phase4c2-replay.md), keep the same shell and run the following. On the original Mac the prepared panel is at `runs/phase4c2/review`.

~~~sh
set -eo pipefail
python3 -B -m tests.phase4c2_review_audit "$panel" | cmp - docs/phase4c2-review.json
~~~

This only reads the frozen package and exercises synthetic evaluator inputs. No model or native tokenizer is used.
