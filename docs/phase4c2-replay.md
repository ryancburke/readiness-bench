# Phase 4C.2 · Offline reproduction and blinded review

The entire exercise uses the Python standard library, synthetic prompts, archived token receipts and deterministic MOCK answers. No weights, tokenizer libraries, runtime, network, credentials or paid services are required. The expected [decision](phase4c2-evidence/decision.json) is a hold. Use Python 3.12 or newer with SQLite and a shell supporting pipefail. Never add files to a frozen package.

## Rebuild from a clean checkout

These commands use fresh private paths. Successful comparisons are silent. The two parent copies allow the separate verifier to check exact row selection and untouched prompt and answer bytes. The 4C.2 CLI itself rebuilds both in memory.

~~~sh
set -eo pipefail
review=$(mktemp -d)
evidence=docs/phase4c2-evidence
panel="$review/panel"
python3 -B -m readiness_bench.phase4c1 create "$review/core" | cmp - docs/phase4c1-evidence/decision.json
python3 -B -m readiness_bench.phase4c1a create "$review/amendment" | cmp - docs/phase4c1a-evidence/decision.json
python3 -B -m readiness_bench.phase4c2 create "$panel" | cmp - "$evidence/decision.json"
python3 -B -m readiness_bench.phase4c2 verify "$panel" | cmp - "$evidence/decision.json"
python3 -B -m tests.phase4c2_independent "$panel" "$review/core" "$review/amendment" | cmp - "$evidence/independent.json"
python3 -B -m unittest -v tests.test_phase4c2
~~~

Run `python3 -m unittest -v` for the whole project. For a separate verification of all previous cases and both sets of reader forms follow the [parent guide](phase4c1a-replay.md). On the original Mac the prepared 4C.2 package is under `runs/phase4c2/review`. Do not distribute that folder.

## Exercise the durable mock collector

Use the variables above. The journal must be a fresh path outside the package. Each event is flushed and synchronised before the next step. A read-only audit accepts only the expected programmed stream or an exact prefix ending after a crash. It rejects reordered records, duplicate reservations, altered raw responses, unexpected bytes and activity after a stop. A byte prefix without the final close cannot yield an analysis. This is intentionally a mock verifier. A future live collector needs independent validation of actual worker reports, timing and isolation.

~~~sh
set -eo pipefail
for scenario in complete interrupt timeout cap memory transport block identity
do
  log="$review/$scenario.jsonl"
  python3 -B -m readiness_bench.phase4c2 rehearse "$panel" "$log" --scenario "$scenario" > "$review/$scenario.json"
  python3 -B -m readiness_bench.phase4c2 audit "$panel" "$log" --scenario "$scenario" | cmp - "$review/$scenario.json"
done
cmp "$review/complete.jsonl" "$panel/mock/journal.jsonl"
python3 -B - "$review" "$evidence" <<'PY'
import json, sys
from pathlib import Path
folder, proof = map(Path, sys.argv[1:])
receipts = json.loads((proof/"rehearsal.json").read_bytes())["journals"]
for name, receipt in receipts.items():
    assert receipt == json.loads((folder/(name+".json")).read_bytes())
    print(name, receipt["stop"], receipt["reserved"], receipt["scoring_allowed_for_mock"])
PY
~~~

An intentional interruption reserves three slots and leaves the third open. The remaining 8,253 are missing. Each other breach preserves the third raw receipt, identifies its cause and stops. A normal stop with malformed text remains an invalid observation on the completed tape. No true worker response can enter this command. Artificial latency, token and memory values are test inputs only.

## Where to inspect the design

| File inside the panel | What to check |
|---|---|
| `public/prompts.jsonl` | 2,064 opaque ID and text envelopes. Only the text string goes to the test double |
| `plan/slots.jsonl` | One-based slot and parent row, exact prompt and historical turn hashes, input counts, record and instruction offsets. No answers |
| `plan/snapshots.json` | Pinned historical model, file and runtime identities. No live verification |
| `private/key.jsonl` | Original and supplemental keys, worlds, group labels and order links. Keep private |
| `mock/journal.jsonl` | Synthetic reservations and raw receipts, four block closes and final close |
| `mock/analysis.json` | Original analysis, seven evidence comparisons, order experiments, components and transitions. All results are programmed |
| `blind/original/` and `blind/supplement/` | Separate worksheet and blank answer template for each form |
| `private/original-readers.json` and `private/supplement-readers.json` | Coordinator-only reader keys |
| `design.json`, `rehearsal.json`, `readers.json`, `manifest.json`, `decision.json` | Budget, coverage, checks, provenance and stop |

The object `mock/analysis.json` uses anonymous mock arms in the locked block order. Join action and component IDs back to the private key for task, unit, condition and target. The order-cell codes give candidate reversal first and option reversal second. The empty conditional rates in `pairs.by_block` are null. Each original or supplemental comparison has a left and right ID. `outcomes` retains action, grade and world-specific risk. A missing component produces no implied choice. These records exercise the analysis pipeline and provide no empirical evidence about the named configurations.

## Independent readers

**No reader has been contacted through this work.** Obtain permission before sharing. Only send the assigned worksheet and matching blank response file from each set. Never share this guide, review conclusions, inspector, keys, journal or whole directory. Use independent numerate readers outside the workplace who have not seen the keys or outcomes. Avoid real company information and identifiable data.

* Aim for eight independent readings per set of four forms, two per version. A participant may complete one original form and one supplemental form in separate sittings. The sets are disjoint. Give readers a break and allow a calculator. No discussion before individual responses. Do not recruit selectively to replace dissent.
* Assign sequential anonymous IDs r001, r002, and so on. Rotate forms 1 through 4 in enrolment order. Retain the assigned number when someone skips a form. Each original form has 12 items, each supplemental form 16. Preserve the two filenames separately in a private returns directory outside the package, for example `r001-original-1.jsonl` and `r001-supplement-1.jsonl`.
* Keep raw returns unchanged. Use the template schema and a JSON boolean for ambiguity. For a paper response preserve the original securely and check transcription independently. Record missing responses, disagreements and any format correction separately. The checker rejects malformed submissions, duplicate codes and unexpected files. It flags omissions, incomplete fields, assignment deviations, ambiguity and differences from the key. It reports fingerprints and flags without copying free text. Complete counts do not measure agreement or reader independence.
* Review reasoning even for matching labels. Classify each dispute as wording, authority, units, interpretation of uncertainty, candidate mapping, calculation, reference, or leakage. Resolve material disputes independently, log the reasoning and preserve dissent. Original and supplemental items must be distinguished. The added direct energy items all target B, limiting evidence about label preference. The [parent guide](phase4c1a-replay.md) gives the remaining qualifications.

To verify zero returns in a clean reproduction use a new empty directory. Later, with separate permission, the same read-only command can summarise the properly named anonymised returns outside the package. The archived status never changes automatically.

~~~sh
set -eo pipefail
mkdir "$review/returns"
python3 -B -m readiness_bench.phase4c2 readers "$panel" "$review/returns" | cmp - "$evidence/readers.json"
~~~

The local preservation inventory at `runs/phase4c2/history.json` covers 5,611 earlier files including 28 ledgers. Its SHA-256 is `0ed5ad915aa05f649c216edb0f63ed90c4de8ec4c4779d606b21e3096589611f`. It includes the preceding 5,575-file inventory and the additional 4C.1a work. It excludes this phase, model assets, environments, temporary caches, symlinks and system metadata. On the original Mac use `python3 -B runs/phase4c2/history.py` to compare with the preservation copy. Tracked history is also available at the parent commit in the manifest.
