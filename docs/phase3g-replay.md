# Phase 3G · Offline reproduction

Use Python 3.11+ with SQLite from the repository root. The following
checks require no local weights, inference, credentials or network.
Choose a fresh path for `review`. The archive is write-once.

```sh
python3 -m unittest -v
review=runs/review-3g
archive=docs/phase3g-evidence/14b
python3 -m readiness_bench.phase3g create "$review"
python3 -m readiness_bench.phase3g verify "$review"
python3 -m readiness_bench.phase3g audit "$review" "$archive" > "$review/score.json"
cmp "$review/score.json" "$archive/score.json"
python3 -m readiness_bench.phase3g compare "$review" "$archive" --prior docs/phase3f-evidence/14b > "$review/repeats.json"
cmp "$review/repeats.json" docs/phase3g-evidence/repeats.json
```

Successful `cmp` commands produce no output. The panel constructor
recreates the Phase 3F inputs from the synthetic factories, checks both
original fingerprints and builds a new schedule. The offline audit
recalculates the scores from every recorded reply. The comparison
recreates the 3F panel in a temporary directory, validates both archives
and compares only the 144 identical prompts. Changes to a file can be
detected relative to committed hashes. Hashes alone cannot attest to
the machine that produced the records.

## How to read the records

- The same row index links `prompts.jsonl`, `private/key.jsonl` and
  [responses.jsonl](phase3g-evidence/14b/responses.jsonl). Opaque call IDs
  differ from the 3F IDs even for identical prompts. Only the private key
  contains `source_call`, a link to the original presentation.
- In the [score](phase3g-evidence/14b/score.json), `base` and `matched_eight`
  use `origin.cue.direction`. For example, `NORMAL.ALL.higher` uses
  numbers derived under NORMAL, names ALL in the policy line and asks
  for the larger number. Each base cell has 48 observations. Each
  alternative presentation has eight, including a corresponding base
  subset for comparison.
- `cue_pairs` switches the displayed word from ALL to NORMAL. A gain
  means the first response failed and the second succeeded. `direction_pairs`
  compares requested directions within the same two rates and cue.
  `presentation` undoes renaming before counting physical changes.
- `effects_pp` reports percentage points over factories. For a fixed
  direction (or both correct jointly), write `aa, an, na, nn` for
  correctness with origin first, cue second. The mean cue effect is
  `[(an − aa) + (nn − na)] / 2`. The mean origin effect is
  `[(na − aa) + (nn − an)] / 2`. Their sum is `nn − aa`.
  Interaction is `(nn − na) − (an − aa)`. See the [design](phase3g-plan.md)
  for weighting, intervals and limitations.

## Generation record

The original execution used the frozen code in `5a6def0`. It copied
only the generated `prompts.jsonl` to `runs/phase3g/inputs`. The isolated
worker received one message per context, without filesystem tools or
the key. The controller verified the [worker and input
hashes](../readiness_bench/phase3g/pins.json) before any reservation.
The preflight operation encodes text only. Greedy generation starts
after all input receipts match.

The following records the original commands for provenance. **Do not run
these for replay.** Another live run needs separate authorization and
fresh paths. The current archives and ledgers must remain intact.

```sh
python3 -m readiness_bench.phase3g run runs/phase3g/inputs runs/phase3g/observed-14b --assets runs/phase3a/assets --weights runs/phase3b/large/model --budget 576
python3 -m readiness_bench.phase3g score runs/phase3g/pilot runs/phase3g/observed-14b --export docs/phase3g-evidence/14b
```

The [worker](../readiness_bench/comparison/worker14.py) constructs
the native non-thinking template and checks exact round trips. The driver
reserves each call in SQLite before sending it. The controller exports
the original manifest, raw rows, timings, report and digest after the
worker exits. The SQLite file, local tokenizer and weights stay outside Git.
