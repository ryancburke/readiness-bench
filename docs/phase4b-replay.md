# Phase 4B · Replay the local calibration

Run at repository root with Python 3.12+ and standard-library SQLite. These commands recreate the prompts, check the recorded replies and recalculate scores. They need no weights, model runtime, credentials, inference or network. Choose a new directory each time. The archive is write-once.

~~~sh
review=$(mktemp -d)
evidence=docs/phase4b-evidence
python3 -B -m readiness_bench.phase4b create "$review/panel"
python3 -B -m readiness_bench.phase4b verify "$review/panel"
for model in 4b 14b gemma
do
    python3 -B -m readiness_bench.phase4b audit "$review/panel" "$model" "$evidence/$model" > "$review/$model.json"
    cmp "$review/$model.json" "$evidence/$model/score.json"
done
python3 -B -m readiness_bench.phase4b compare "$review/panel" "$evidence" > "$review/comparison.json"
cmp "$review/comparison.json" "$evidence/comparison.json"
python3 -B tests/phase4b_independent.py "$review/panel/prompts.jsonl" "$evidence" > "$review/independent.json"
cmp "$review/independent.json" "$evidence/independent.json"
python3 -B -m tests.phase4b_matched "$review/panel/prompts.jsonl" "$evidence" > "$review/matched.json"
cmp "$review/matched.json" "$evidence/matched.json"
python3 -m unittest -v tests.test_phase4b tests.test_phase4b_archive
~~~

Successful comparisons are silent. Run `python3 -m unittest -v` for the whole repository. The tests use temporary directories, saved responses and synthetic fault injection. No test calls a model.

The [additional matched check](../tests/phase4b_matched.py) was written after the scores were known. It masks only the displayed decimals and checks for exactly two opposite targets per group. Its one-based row numbers identify the member requiring A and the member requiring B. It is separate from the locked comparison.

## How to inspect one answer

The [frozen plan](phase4b-plan.md) numbers the eight tables. Equal line numbers in the generated `prompts.jsonl`, `private/key.jsonl` and the three archived `responses.jsonl` files refer to the same trial. Check the opaque call ID and prompt digest as well. In the generated key, `first` is the line at the top of the rate table. `order` is the sequence of permitted outputs with I standing for INSUFFICIENT. The key records the underlying policy and alias even for plain prompts where the model sees neither.

In each score, the per-table `actions` list runs higher A-first, higher B-first, lower A-first, lower B-first. Its `directions` list scores the higher/lower pair for A-first and B-first respectively. The `row_order` fields compare the two orders with the requested direction held fixed. The `wording` and cross-model `paired` entries distinguish gains, losses and ties on the same calls, then list which tables were complete on both sides, only one side or neither. An omitted category in a count dictionary has zero observations. The [independent reader](../tests/phase4b_independent.py) uses the displayed A/B rates as the table identifier and exact decimal comparison. It has no project imports.

## Execution and provenance

The controlling code was frozen at `111571f4f1ed98853e8f38c36369a4eb2bf6d76f`. The [pins](../readiness_bench/phase4b/pins.json) bind the generated panel, key, three Phase 3F worker identities, ordered native inputs and parent receipts. Only `prompts.jsonl` was copied to the collection directory. For each configuration, generation began after native preflight matched the independent token hashes. The native Qwen 14B template includes the empty thinking block used previously. The Gemma template uses its native single user turn. No system or prior chat message was supplied.

An original run used the `run` subcommand with the public directory, configuration, new ledger directory, existing local assets and an exact budget of 96. Each model ran once. A replay uses `audit` and `compare` only. Launching another model generation is outside this review. A user with the original local ledgers can also compare those against the portable records without invoking any worker.

~~~sh
for model in 4b 14b gemma
do
    python3 -B -m readiness_bench.phase4b score runs/phase4b/pilot "$model" "runs/phase4b/observed-$model" | cmp - "docs/phase4b-evidence/$model/score.json"
done
~~~

Each portable folder holds the original run manifest including device, model revision, runtime, native receipts and driver code hashes, the unedited replies, elapsed time, score and composite digest. Raw ledgers remain local. Fingerprints detect changes relative to this record. They cannot independently establish provenance or guarantee identical greedy outputs on a different runtime or device.

## Local preservation check

The original workspace retained the pre-run list of 5,445 historical run files including 21 ledger files. Its SHA-256 digest and the three new ledger digests are below. The list excludes model assets, virtual environments, caches, symlinks, system metadata and the new Phase 4B directory. Worker validation separately checks the installed model files. The historical contents matched after collection and testing. The portable replay above does not require these machine-local files.

~~~text
2908c68ca69330c0e179ae19e380d809ded9ab931da35444eca1f6c58449e84a  runs/phase4b/history.json
9fecdc83c13bbb69db9ce8bc7d59a523716822fe5deae414eb23aa2c68bdbef4  runs/phase4b/observed-4b/ledger.sqlite
bb0b59dbc76d6097230ee96727242c32811a8102b4b94d180d3c2cdf726c7854  runs/phase4b/observed-14b/ledger.sqlite
432fe8edca3f4fea42cb565d272632e6d206f70d5356173df2146ef0abf395a4  runs/phase4b/observed-gemma/ledger.sqlite
~~~
