# Phase 3A.1 · Response format calibration

Frozen before new responses. One small engineering check with the same
local Qwen configuration. The [original 96 replies](phase3a-results.md)
remain a separate result. There is no rescoring, model search, external
inference, evaluation of readiness or Phase 3B dispatch here.

## Fixed sample and interventions

The [versioned panel](../readiness_bench/calibration/panel.py) pins
the case text, shuffled order, template receipts and original worker identity.
Twelve new synthetic cases each receive the following five treatments.

| Arm | Format instruction | Maximum generated tokens |
|---|---|---:|
| last-32 | Exact label after evidence | 32 |
| first-32 | Same instruction before evidence | 32 |
| last-128 | Exact label after evidence | 128 |
| first-128 | Same instruction before evidence | 128 |
| json-32 | One JSON decision field after evidence | 32 |

The instruction moves unchanged across the four label arms. It explicitly
prohibits extra text, which differs from Phase 3A. Paired budgets have
identical prompt bytes. The JSON arm is a separate prompt-and-parser
intervention compared only with last-32. No token forcing or constrained
decoding. There is no clean comparison with Phase 3A because the cases,
wording and tasks differ.

Three literal copies check basic instruction following. Three direct
count comparisons include an unknown value. Six shipping-cost ratios
require aggregation with distracting priority batches. Two have supplied
rules, two give the same answer under either rule and two require abstention.
Each task group balances A, B and INSUFFICIENT. Literal copies are controls.
A copied INSUFFICIENT is not evidence of uncertainty recognition.

## Dispatch and analysis

Use the verified model, template, greedy decoding, seed 31001, 2,048-token
window, 90-second request ceiling and 12 GiB worker guard from Phase 3A.
One stateless user message per call. Check every rendered input before
generation. Exactly 60 scheduled calls, one trial each, no retries,
no additional smoke generation. At most 4,224 generated tokens and
10 minutes for the scored schedule including the worker change. Stop on
mismatch, loss of isolation, timeout or memory breach. Reserve each slot
before dispatch. Keep completed, failed, interrupted and unattempted slots.
Do not adapt to the results or extend the run.

Use one isolated worker at a time. The frozen worker accepts one output
cap per launch. Shuffle within blocks using seed 31011, run 128 first
and then 32. Interpret latency descriptively because cap is confounded
with block order. Two caps measure stopping behaviour on the same input.
They do not give independent samples or fix prose already in the prefix.

- Primary outcome is contract-valid replies out of 12 per arm. Labels
  allow trimming only outer ASCII spaces, tabs, CR and LF. JSON must be
  one complete object with a single unique key `decision` and an exact
  string value `A`, `B` or `INSUFFICIENT`. Reject prose, fences, other keys,
  duplicate keys, coercions and multiple values. Never search for a label.
- Report natural stops, length caps, unavailable calls, correct actions on
  all scheduled calls, accuracy among valid decisions where defined,
  action counts and per-task results. Count unsupported actions on the three
  genuinely indeterminate cases separately. Show matched validity gains
  and losses for placement at each cap, cap at each placement and JSON
  against last-32. Use descriptive counts on 12 fixed cases.
- A candidate must yield 12/12 valid natural stops, 3/3 correct copies
  and at least 2/3 correct direct comparisons. One invalid response already
  exceeds the previous 5% operational screen. A full pass on 12 does not
  certify a population rate. Do not select on shipping accuracy. Flag
  2/6 or worse on shipping for possible floor effects.
- Prefer the first passing exact-label arm in the table, favouring the
  smaller budget, then the final position. A passing JSON arm alone
  supports a separate structured contract for consideration. If none pass,
  report the blockage. No method is promoted directly into a scored study.
  Require the same interface check on each prospective configuration and
  independent review before the main comparison.
