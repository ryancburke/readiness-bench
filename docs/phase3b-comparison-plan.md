# Phase 3B · Frozen two-configuration comparison

Exploratory comparison on 24 new synthetic manufacturing sites. This
record follows the [original proposal](phase3b-plan.md), the reviewed
[4B diagnostic](phase3b-swap-results.md) and the agreed counterbalancing
revision. Preserve the observed 4B interface failures. Do not select or
tune either configuration on the new tasks. Independent human validation
is pending. No result can certify business adequacy or deployment.

## Two configurations

Use the exact original MLX Qwen3-4B-Instruct-2507 4-bit worker for the
baseline. Select [MLX Qwen3-14B at 4 bits](https://huggingface.co/mlx-community/Qwen3-14B-4bit/tree/a4d9b2df59d2c150bef02fcbe0d91046b7ca33a4)
as the larger dense configuration. Its public files are about 8.32 GB.
It fits the projected 12 GiB worker budget on this 24 GiB Apple M4 Pro
with a short context and only one model loaded. Both use group size 64
and the same tokenizer vocabulary and local MLX runtime. The 14B model
uses the [native non-thinking switch](https://huggingface.co/Qwen/Qwen3-14B)
which adds four template tokens. The later [4B Instruct release](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)
has a different training history. Selection is based on fit, family and
interface compatibility. No independent capability ranking is assumed.
Parameter count, training and template differences cannot be separated.

One fresh user turn, no tools, history, paid inference, prefix sharing
or remote connections. Fixed seed 31001, greedy argmax, 2,048-token
window, 32 generated tokens and the Phase 3A.1 last-32 label contract.
Preflight exact token IDs and reserve the full response space. Capture
raw replies including partial text, stop reasons, tokens, latency and
peak memory. One attempt per cell. No resampling. Stop on isolation or
identity drift, truncation, worker breach, 90 seconds per request or
30 minutes per block. Keep every failure, interruption and missing slot.

## Schedule

- Reuse the archived 4B calibration and swap replies. Give 14B exactly
  the same 60 calibration calls at their original caps and 12 label-swap
  calls. Check the original [last-32 criteria](phase3a1-plan.md) and
  [swap flags](phase3b-swap-plan.md) explicitly. Keep the requested
  exploratory comparison separate from evidence of interface adequacy.
  A failed screen triggers review, blocks claims of adequacy and must be
  disclosed. No model-specific prompt changes or cherry-picking.
- Each configuration gets the **same 288 public prompts** in a fixed
  shuffled order. The base panel is 24 sites × 4 representations ×
  2 guidance levels. R0 uses coded tables and a complete key. R1 uses
  descriptive headers. R2 expresses a typed relational semantic layer.
  R3 is a textual graph of typed nodes and edges. A graph database,
  retrieval and ontology reasoning are outside this comparison.
- A further 48 prompts per model withhold policy in R0 and R2, goal
  only. The remaining 48 per model vary entity labels, option order or
  evidence group order on eight prespecified sites in R0 and R2, goal
  only. The diagnostic base calls are part of the 192 base prompts.
  No double-counting. Maximum new calls are 72 + 288 + 288 = 648.
- The [generator](../readiness_bench/comparison/sites.py) fixes seed 32021.
  Each site has six runs, six readings and four dated assignments. Two
  meters exchange lines partway through the month. A run joins its reading
  by ID and one assignment by meter and half-open date interval. The
  decision is which line has higher eligible total kWh per total kg.
  Both guidance levels give the metric. Only the steps condition gives
  the sequence of operations.
- The 24 slots are the Cartesian product of six answer orders, winning
  letter and first evidence letter. Within each order use (winner, first)
  AA, BB, AB, BA. Orders are ABI, AIB, IAB, BAI, BIA, IBA with I expanded
  to INSUFFICIENT. The eight checks use slots 4, 6, 7, 9, 15, 16, 18, 21.
  Each stratum × rule × margin cell occurs three times overall and once
  in this subset. The smaller of the two relative policy gaps is in
  [0.10, 0.25) or [0.25, 0.60). The denominator is the higher intensity.
- Generate physical records before assigning the visible rule or target
  letter. For the hidden diagnostic use separate orientations and orders
  independent of the private rule, two of each answer order per stratum.
  The 12 stable sites require the shared winner. The 12 reversals require
  abstention. Never compare a hidden presentation to a supplied one as
  a pure policy effect. Keep identifiers, assignment, reference actions
  and calculation results outside the model input. Verify the three
  tables by SQL, exact products and visible prompt reconstruction.

## Frozen analysis

Use only the one assigned base presentation per site for each primary
cell. Y is correct scheduled actions as a percentage. Count invalid text,
failures and missing slots as unsuccessful. Report conditional validity,
unnecessary abstentions and unsupported choices separately. A natural
stop or a correctly formed label is insufficient evidence of reasoning.

1. For each configuration compute the R2 minus R0 goal-only gain.
   Compare the gains as 4B minus 14B. Positive means a larger improvement
   for 4B. Also report 14B R0 minus 4B R2, the substitution contrast.
2. Keep the original guidance interaction over R0 and R1, steps minus goal
   for 4B minus the corresponding gain for 14B. Report each view, R1 minus
   R0 and R3 minus R2. Infer no pure structure effect without independent
   controls for input length.
3. Preserve all paired wins and losses and report 95% descriptive
   intervals with the earlier 2,000-draw stratified whole-site bootstrap.
   Keep the same site in both models and all conditions. Report
   degeneracy. No significance, equivalence or power claim.
4. For each transformation report action changes after mapping letters
   back, both-correct, both-wrong, gains, losses and unavailable pairs.
   For decisive pairs only two matching physical entity choices are
   consistent. Compare the preparation interaction on the **same eight
   sites** under each variation. Flag direction reversals. Keep all extra
   calls out of primary rates. Compare with simple deterministic rules
   including constant letters, first entity, first option, ignoring policy,
   misjoining meters and numerical shortcuts. Report action concentration.
5. Treat observed costs and response times as descriptive. No company
   data, cost quotes, hardware-level power measurements or acceptable
   non-inferiority margins are available. No economic decision follows
   from these scores alone.
