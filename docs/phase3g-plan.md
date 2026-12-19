# Phase 3G · Does a redundant policy word change a numeric comparison?

Exploratory follow-up to [Phase 3F](phase3f-live-results.md) at `8abe101`.
The anomaly was selected after seeing those results. On the 48 NORMAL
official-rate tables Qwen3-14B picked the smaller number 46 times when asked
for the higher value. On ALL tables it did so 28 times. Both the numbers
and the policy word had changed. The 48 sites and their outcomes are known.
This is a diagnostic on one local configuration, outside the primary
[guidance comparison](../PROTOCOL.md). Human review is pending.

## Frozen design

Take all 144 official-rate prompts in the pinned 3F panel. Within each
one, cross the requested direction (`higher` or `lower`) with the final
policy cue (`Local rule: ALL.` or `Local rule: NORMAL.`). The shared
definitions, eligibility statement, rates, units, row order, response
contract and all other text stay byte-identical. Every chat has 124
input tokens on the pinned tokenizer. No extra examples or explanations.

**Origin** records which 3F rule generated the two numbers. **Cue** is
the rule named in the final policy line. The model sees only the one
official rate per line and the cue, with definitions of both policies.
A switched cue describes a hypothetical plant reporting those same
already-filtered rates under that policy. It makes no claim that applying
a different filter to the original raw readings would preserve the rates.
There are no raw rows to refilter or candidate columns to select.
The larger and smaller decimal values are distinct. Their ordering must
match the original exact-ratio key before any rendering is accepted.

| Allocation | Count |
|---|---:|
| 48 factories × 2 numeric origins × 2 cues × 2 directions | 384 |
| 8 of those factories × 3 alternate presentations × 8 cells | 192 |
| Total new generations including 144 planned identical-prompt checks | 576 |

Each base cell balances the six response orders, two row orders and
two target letters jointly. Inherit the eight sites from 3D. Vary only
line names, only option order or only evidence order. Map renamed lines
back before comparing physical choices. Keep all alternates out of base
estimates. Each pair uses fresh contexts, one shuffled schedule with
seed string `37001/order` and unique IDs under `phase3g-v1`.

## Analysis fixed before generation

1. Reproduce the 144 original prompts with the original cue and `higher`.
   Check the 3F archive digest, prompt and input receipts, raw output
   text, stop and token count. Report any differences. Retain the fresh
   measurements in every factorial contrast. Repeats measure stability.
2. **Primary diagnostic.** On the 48 NORMAL-origin base tables, change
   only the cue from ALL to NORMAL while asking for the higher value.
   Report gains, losses and the paired change in exact success. Repeat
   for ALL-origin tables. A cue effect at fixed numbers establishes
   sensitivity to that wording in this template. Remaining differences
   by origin can reflect any property of the numeric tables.
3. For each direction report the mean cue effect across both origins,
   the mean origin effect across both cues and the difference in cue
   effects between origins. Use NORMAL minus ALL throughout. The first
   two effects sum exactly to the difference between the two historical
   combinations in the fresh run. The split averages the two possible
   paths between them. Also report the cue effect on accuracy for lower
   minus that for higher. A successful lower response alone can arise
   from an invariant preference for smaller numbers.
4. For fixed numbers and cue classify direction pairs as both correct,
   always smaller, always larger, both reversed, abstention, or unavailable
   (including invalid output, with priority over abstention). Report the
   cue effect on both-correct success. Tabulate letter and first-position
   choices, changes on the matched eight and any sign changes. All tables
   are answerable. No behavior proves a particular internal computation.
5. Average within factory first. Use the existing 2,000 whole-factory
   bootstrap draws, seed 23002, retaining 24 stable and 24 reversal
   factories per draw. Report exploratory percentile intervals and flag
   constant draws. The eight alternates have descriptive checks only.
   These intervals condition on the generator and template. No correction
   for selection or multiplicity and no general capability claim.

## Run constraints

Only the existing 4-bit MLX Qwen3-14B, native non-thinking template,
greedy decoding, seed 31001, 2,048 context limit, 32 output tokens,
90 s/request, 12 GiB worker peak guard and 45 minutes after preflight.
[Hashes](../readiness_bench/phase3g/pins.json) bind the schedule, private key,
worker, ordered token receipts and 3F evidence. A public-only runner uses
the network-denied worker. Only operation, visible text and cap reach
it. Verify all inputs before reserving calls. Stop on infrastructure
failure and retain the write-once ledger. No retries, prompt repairs,
dropped failures or adaptive extensions. Score all scheduled actions,
including INSUFFICIENT, with the original strict label parser. Report
completed-pair sensitivity separately. No other model or readiness
level is part of this run.
