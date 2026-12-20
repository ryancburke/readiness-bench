# Phase 4C.0 · Check the recordings offline

Use the repository root and Python 3.12+ with the standard library and SQLite. These commands recreate the input panel, verify the archived responses, score them twice and compare the files byte for byte. They require no model, MLX, credentials or network. They generate no new answers.

~~~sh
review=$(mktemp -d)
evidence=docs/phase4c0-evidence
python3 -B -m readiness_bench.phase4c0 create "$review/panel"
python3 -B -m readiness_bench.phase4c0 verify "$review/panel"
for model in 4b 9b
do
    python3 -B -m readiness_bench.phase4c0 audit "$review/panel" "$model" "$evidence/$model" > "$review/$model.json"
    cmp "$review/$model.json" "$evidence/$model/score.json"
done
python3 -B -m readiness_bench.phase4c0 compare "$review/panel" "$evidence" > "$review/comparison.json"
cmp "$review/comparison.json" "$evidence/comparison.json"
python3 -B -m tests.phase4c0_independent "$review/panel/prompts.jsonl" "$evidence" > "$review/independent.json"
cmp "$review/independent.json" "$evidence/independent.json"
python3 -B -m unittest -v tests.test_phase4c0 tests.test_phase4c0_archive
~~~

A successful `cmp` is silent. The complete repository suite is `python3 -m unittest -v`. The independent count uses the [existing decimal reader](../tests/phase4b1_independent.py). It obtains the answer from the two visible rows and the direction word, without loading benchmark code or the private key. This checks arithmetic, alignment and counts. Human interpretation of the task remains a separate question.

## Trace the example

The generated `prompts.jsonl`, private key and portable response files have the same ordering. Inspect the eight higher requests for tables 2 and 6. The first four use energy wording, the next four generic wording. Within each set the two row orders of table 2 precede those of table 6.

~~~sh
for i in 6 22 56 58 57 33 40 60
do
    sed -n "${i}p" "$review/panel/prompts.jsonl"
    sed -n "${i}p" "$evidence/4b/responses.jsonl"
    sed -n "${i}p" "$evidence/9b/responses.jsonl"
done
~~~

Inspect `raw.response.text`, `call` and `prompt_sha256`. In the scores `plain` is the primary business question. Every table lists actions in the order higher A-first, higher B-first, lower A-first, lower B-first. A right-only success in `plain_to_generic` is a gain for generic wording. In `paired_4b_to_9b` it is a gain for 9B. Empty count categories are omitted.

## Original local run

The [plan](phase4c0-plan.md), workers, [snapshot checksums](../readiness_bench/phase4c0/model.json), [wheel hashes](../readiness_bench/phase4c0/requirements.txt), tests and [input signatures](../readiness_bench/phase4c0/pins.json) were frozen in `3464ac9399f1414638494471d2c2e91742a865ba`. The 4B worker fingerprint matches [Phase 4B.1](../readiness_bench/phase4b1/pins.json). The 9B snapshot was retrieved from [this revision](https://huggingface.co/mlx-community/Qwen3.5-9B-4bit/tree/8b2b98c00a6b4d291155e4890773ca8f769aee53). Files were checked against the repository object IDs or LFS SHA-256 digests, then bound to local SHA-256 hashes. Only the new worker uses the new virtual environment.

The public input directory contained only a copy of `prompts.jsonl`. Both encode-only preflights matched independent token receipts. The controller ran the 4B and 9B blocks sequentially with exactly 64 generation slots each and separate ledgers. Both workers closed before scoring. The portable records are in `e1fdf659b4e1b74bb331994378bf6e1e3d81b5d9`. Replaying the arithmetic is deterministic. Hardware, runtime and model differences can affect a fresh generation.

On the original Mac the following optional checks also compare the SQLite scores and tokenizer receipts to the portable evidence and original tokenization pass. The last command requires the local tokenizer package and reads two tokenizer JSON files without loading weights.

~~~sh
for model in 4b 9b
do
    python3 -B -m readiness_bench.phase4c0 score runs/phase4c0/pilot "$model" "runs/phase4c0/observed-$model" | cmp - "$evidence/$model/score.json"
done
runs/phase4c0/assets/venv/bin/python -I -B tests/phase4c0_tokens.py "$review/panel/prompts.jsonl" runs/phase3a/assets/model runs/phase4c0/assets/model | cmp - runs/phase4c0/encoded.json
~~~

Both local databases passed SQLite integrity and foreign-key checks. Each has 64 unique reservations and 64 matching raw records in schedule order. The preservation manifest covers 5,516 files in older runs including 26 ledger files, excluding assets, environments, temporary caches, symlinks, system metadata and Phase 4C.0 itself. All matched after collection. Historical tracked evidence remains in Git. These checks detect changes relative to the original records and do not provide independent hardware attestation.

~~~text
9cf22111405814dbb23d146d65d8c67c8d994f29839302de0aa689bad0e68684  runs/phase4c0/history.json
c982d7da17037594ecc768496280e049da80719ef8ebc0d1286357cdaedde4a8  runs/phase4c0/observed-4b/ledger.sqlite
6360dd5de251b54385a8654bd2d5e7bfbf68c6b433cdd5cea633d9319fc35062  runs/phase4c0/observed-9b/ledger.sqlite
~~~
