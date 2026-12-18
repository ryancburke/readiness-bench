# Phase 3A.1 · Valid replies exposed a decision problem

**60/60 replies met their required format and stopped naturally.** The
same local 4-bit Qwen3-4B-Instruct-2507 used in Phase 3A answered all
12 fresh cases in each of five conditions. The 60 calls represent
**12 matched cases**. The calibrated interface can return actions.
Its reliability on calculations and ambiguous decisions remains poor.

The [prospective plan](phase3a1-plan.md) and case text were frozen in
`ab59d81`. Dispatch and scoring were committed in `8810baf` before
generation. The [original Phase 3A result](phase3a-results.md) remains
0/96 usable responses. Different examples, question wording and a stronger
instruction against extra text prevent attributing the difference between
studies to one change. None of the original prompts were rerun.

## Observations

| Format instruction | Cap | Valid | Correct | Copy | Compare | Shipping | Unsupported on ambiguous | Generated tokens |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Label last | 32 | 12/12 | 7/12 | 3/3 | 2/3 | 2/6 | 3/3 | 26 |
| Label first | 32 | 12/12 | 9/12 | 3/3 | 3/3 | 3/6 | 2/3 | 28 |
| Label last | 128 | 12/12 | 7/12 | 3/3 | 2/3 | 2/6 | 3/3 | 26 |
| Label first | 128 | 12/12 | 9/12 | 3/3 | 3/3 | 3/6 | 2/3 | 28 |
| JSON last | 32 | 12/12 | 7/12 | 2/3 | 3/3 | 2/6 | 2/3 | 86 |

All scheduled attempts completed without retries. Correctness among valid
replies equals all-scheduled correctness. Every planned pair had two valid
replies. There were zero validity gains and zero losses for placement,
budget and JSON against label-last at 32. The JSON arm prompted a one-field
object with no constrained decoding. It failed the literal copy check by
returning A for a field containing INSUFFICIENT.

### Why the selected format needs a separate decision check

The predeclared rule selects **last-32** as the first exact-label arm
that cleared the format and easy-control checks. All four label arms
cleared those checks. The shipping answers below show why that screen
cannot establish decision quality. Both caps produced byte-identical
label text on every matched input, so each label column covers both caps.

| Shipping case | Governing evidence | Reference | Label last | Label first | JSON decision |
|---|---|---|---|---|---|
| 1 | Exclude priority batches | A | A | A | B |
| 2 | Include priority batches | B | A | A | A |
| 3 | Rule missing, both rules favour A | A | A | A | A |
| 4 | Rule missing, both rules favour B | B | A | B | B |
| 5 | Rule missing, winners differ | INSUFFICIENT | A | A | A |
| 6 | Rule missing, winners differ | INSUFFICIENT | A | A | A |

- The selected arm chose A on all six shipping cases. Its two correct
  answers match the constant-A control exactly. This trips the planned
  floor flag. The sample cannot identify the mechanism behind these choices.
- Every arm chose a depot on both ambiguous shipping cases. Only the
  instruction-first and JSON arms correctly abstained on the missing-count
  comparison. Copying an explicit INSUFFICIENT field is a different task.
- Moving the instruction to the front changed two answers, both to the
  correct action. They were the missing-count comparison and shipping
  case 4. This is a descriptive finding from the same two cases at both
  caps. Selecting the best observed accuracy would bias a follow-up.
- The larger allowance produced no additional generated tokens on the
  matched label tasks. These data say little about tasks needing extended
  computation. The JSON arm used more tokens while changing the contract.

**Recommendation.** Carry last-32 into an independent test of the common
interface. Keep the 3A.1 cases out of the substantive data-readiness
comparison. Use fresh cases and physical label swaps to detect a model
that repeats one letter. The [Phase 3B proposal](phase3b-plan.md) specifies
the decision to make if this persists.

## Evidence and replay

One worker at a time ran in the network-disabled macOS sandbox on the
same M4 Pro. The model revision, weights, chat template, worker code,
precision, device, stop tokens, runtime versions and isolation checks
matched the archived Phase 3A identity. The driver prechecked 42–183
input tokens per request. Total usage was 6,914 input and 194 generated
tokens including stop tokens. The schedule took 18.14 seconds including
the switch between cap blocks and excluding initial setup. Highest
reported worker memory was 2.55 GiB. No model was downloaded and no
external inference was used. Monetary and energy costs remain unmeasured.

[Run manifest](phase3a1-evidence/run.json) ·
[All raw replies](phase3a1-evidence/responses.jsonl) ·
[Scored results](phase3a1-evidence/score.json) ·
[Timing](phase3a1-evidence/timing.json)

The offline audit checks the archive digest, inputs, worker identity,
schedule, receipts and regenerated scores. Independent checks of SQLite
reservations and response digests, tokenization and integer cross-products
from the visible tables agreed for all 60 calls. Python 3.12 and 3.15
produced byte-identical scores. This is technical verification. Human
review is still pending.

```sh
python3 -m readiness_bench.calibration plan
python3 -m readiness_bench.calibration audit
python3 -m unittest -v
```

On the original Mac, `python3 -m readiness_bench.calibration score
runs/phase3a1/observed` reads the local ledger. All these checks run
without generating responses. For provenance, the live invocation was
`python3 -m readiness_bench.calibration run runs/phase3a1/observed
--assets runs/phase3a/assets --budget 60`. It refuses to overwrite an
existing recording. A new live run would be a separate experiment.
