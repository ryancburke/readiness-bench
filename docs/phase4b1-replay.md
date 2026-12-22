# Phase 4B.1 · Offline reproduction

Use the repository root and Python 3.12+ with standard-library SQLite. The replay uses the frozen records. No model, network, credentials or MLX installation is needed. The run command is deliberately absent. No additional generation is authorised.

~~~sh
review=$(mktemp -d)
evidence=docs/phase4b1-evidence
python3 -B -m readiness_bench.phase4b1 create "$review/panel"
python3 -B -m readiness_bench.phase4b1 verify "$review/panel"
for model in 4b 14b
do
    python3 -B -m readiness_bench.phase4b1 audit "$review/panel" "$model" "$evidence/$model" > "$review/$model.json"
    cmp "$review/$model.json" "$evidence/$model/score.json"
done
python3 -B -m readiness_bench.phase4b1 compare "$review/panel" "$evidence" > "$review/comparison.json"
cmp "$review/comparison.json" "$evidence/comparison.json"
python3 -B tests/phase4b1_independent.py "$review/panel/prompts.jsonl" "$evidence" > "$review/independent.json"
cmp "$review/independent.json" "$evidence/independent.json"
python3 -m unittest -v tests.test_phase4b1 tests.test_phase4b1_archive
~~~

A successful `cmp` is silent. Run `python3 -m unittest -v` for the whole repository. The tests use synthetic fault injection and raw local recordings. No test calls a model.

## Trace a decision

Use the same one-based row number in the generated `prompts.jsonl`, evaluator-only `private/key.jsonl` and both archived response files. For example, these commands display the business and generic versions of the same question from table 6 with A first.

~~~sh
for i in 27 3
do
    sed -n "${i}p" "$review/panel/prompts.jsonl"
    sed -n "${i}p" "$evidence/4b/responses.jsonl"
    sed -n "${i}p" "$evidence/14b/responses.jsonl"
done
~~~

The response text is in `raw.response.text`. The ID and prompt hash bind a response to a scheduled request. The key field `plain` denotes the Phase 4B business question without policy language. Each table's `actions` list in the scores runs higher A-first, higher B-first, lower A-first, lower B-first. In `plain_to_generic`, a right-only success is a gain from changing the wording. In `paired_4b_to_14b`, a right-only success is a gain for 14B. Missing count categories mean zero.

The [independent reader](../tests/phase4b1_independent.py) parses the two visible decimals and question direction and checks all 64 public conditions. It reconstructs the scores without opening the evaluator key or importing the benchmark. The archive tests match each independently scored pair of rates to its planned table number. The controller's records and the reference code are separate from the model environment.

## Original local execution

Commit `b37f690a107f5d76d880c0209f775fa56d325ff9` froze the plan, code, tests, prompt and key hashes, model identities and native token receipts. Only the public file went into `runs/phase4b1/inputs`. The controller launched the existing isolated workers one at a time with an exact budget of 64 each. Each worker matched the pinned token signatures before the first reservation, then received one message per context. The workers closed before scoring. The portable results commit is `5b098c1e2eefc077454388cd9b914f44cce87ab1`.

The following optional commands use the original local ledgers and tokenizer files. The tokenizer utility requires the existing Python environment with `tokenizers` and only reads the local tokenizer JSON files. It does not load model weights.

~~~sh
for model in 4b 14b
do
    python3 -B -m readiness_bench.phase4b1 score runs/phase4b1/pilot "$model" "runs/phase4b1/observed-$model" | cmp - "$evidence/$model/score.json"
done
runs/phase3a/assets/venv/bin/python -B tests/phase4b1_tokens.py "$review/panel/prompts.jsonl" runs/phase3a/assets/model runs/phase3b/large/model | cmp - runs/phase4b1/encoded.json
~~~

SHA-256 digests for the original local preservation snapshot and ledgers follow. The snapshot covers 5,481 previous files including 24 ledger files. It excludes model assets, virtual environments, caches, symlinks, system metadata and the new run directory. Model files were verified separately. Hashes detect changes relative to the record. They cannot independently attest to its physical origin.

~~~text
7cd7af475dcf0dac2ca3fff6676ba9b6ab54857b699ad2be2fff695ea1d3b3e4  runs/phase4b1/history.json
0e0a4b5f484605040fdffef5bc3a33335c736bb7631d48f38537a2db6012f650  runs/phase4b1/observed-4b/ledger.sqlite
0f8c9482ef688f89cfb8dd82f9befb3a3fd27f01f017e075b0834ddde85ff258  runs/phase4b1/observed-14b/ledger.sqlite
~~~
