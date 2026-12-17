# Phase 2C offline reproduction and review

Use a clean checkout, Python 3.11+ with SQLite, and local POSIX storage
with advisory file locking (macOS or Linux). No installation, model, key,
network connection or paid service is needed. All prior studies remain
available under their original commands and pins. Use new paths if these
outputs exist. Reproduction and export refuse overwrites.

## Generate and inspect

```sh
python3 -m unittest -v
python3 -m readiness_bench.experiment reproduce runs/phase2c
python3 -m readiness_bench.experiment verify runs/phase2c
python3 -m readiness_bench.experiment packet runs/phase2c --out runs/phase2c-blind.md
python3 -m readiness_bench.experiment simulate runs/phase2c --out runs/phase2c-scenarios.json
```

The first CLI command builds the 24 sites directly, verifies all hashes
and runs the six injected analyses. It does not need the large historical
sets. To independently rebuild and verify the whole history, allow about
350 MB of additional space and use the following commands. The first
reconstructs Phases 1 and 2A in temporary storage and checks the earlier pins.

```sh
python3 -m readiness_bench.validation reproduce runs/phase2b-history
python3 -m readiness_bench.validation verify runs/phase2b-history
python3 -m readiness_bench.experiment verify runs/phase2c --history runs/phase2b-history
```

| Generated file | Intended use |
|---|---|
| `manifest.json` | Design, panel membership, contract settings and hashes, itself pinned by the source tree |
| `prompts.jsonl` | Opaque ID and exact visible text. Only the text enters the mock. |
| `schedule.jsonl` | Non-model-visible condition, response contract and prompt hash per ID |
| `private/sites.jsonl` | Source events, hidden policy, assignments, attempts, margins and shortcut outcomes |
| `private/answers.jsonl` | Expected actions and task, stratum and site labels |
| `private/inventory.jsonl` | Observations, mapping alternatives, claims, world witnesses, totals, winners and private selection audit |
| `private/audit.json` | Composition, character ranges and sums, shortcut counts and identifiability with private filters |

The first three files suffice for dispatch. The scoring and verification
commands require the entire directory. Using separate paths and checking
hashes mitigates accidental leakage. This code does not isolate a malicious
process or authenticate a copied directory. For a future local deployment,
place the model in a separate process with only the text request available.
Do not mount the checkout, schedules, logs or references in its environment.

## Mock execution

The default panel is minimal. The dry run prints the plan without creating
a directory or consuming a reservation. The budget is compulsory.

```sh
python3 -m readiness_bench.experiment run runs/phase2c runs/quick --mock mixed --budget 96 --dry-run
python3 -m readiness_bench.experiment run runs/phase2c runs/quick --mock mixed --budget 96
python3 -m readiness_bench.experiment replay runs/phase2c runs/quick --out runs/quick-raw.json
python3 -m readiness_bench.experiment score runs/phase2c runs/quick --out runs/quick-score.json
```

| Panel | Calls per configuration and repeat | Intended scope |
|---|---:|---|
| minimal | 96 | Supplied factorial |
| factorial | 192 | Supplied plus hidden |
| ladder | 120 | R0, R1, R2, R4, R5 |
| expanded | 240 | Factorial and ladder union |
| controls | 312 | Evidence interventions and semantic probes |
| full | 552 | All unique prompts |

Use `--repeats N` to schedule separate trials with identical prompt bytes.
Multiply by configurations and repeats. For example, two configurations
with three trials on expanded cost 1,440 calls. A purely illustrative
confirmation with 800 new sites × eight factorial cells × two configurations
× three trials would schedule 38,400 calls before additional controls. This
is a planning example, with no power or expenditure approval.

### Avoid overlapping work

Use a single staged run for a 96 → 192 → 240 progression. Staging preserves
the randomised order within each stage. The following demonstration uses
deterministic mocks to exercise all stages, including deliberately failed
review checks. A future real experiment must pause for review at each stage.

```sh
python3 -m readiness_bench.experiment run runs/phase2c runs/first --mock always-a --panel expanded --budget 240 --staged --stop-after 96
python3 -m readiness_bench.experiment score runs/phase2c runs/first --out runs/first-stage.json
python3 -m readiness_bench.experiment run runs/phase2c runs/first --mock always-a --panel expanded --budget 240 --staged --resume --stop-after 96
python3 -m readiness_bench.experiment run runs/phase2c runs/first --mock always-a --panel expanded --budget 240 --staged --resume
python3 -m readiness_bench.experiment run runs/phase2c runs/second --mock abstain --panel expanded --budget 240 --staged
python3 -m readiness_bench.experiment score runs/phase2c runs/first --compare runs/second --out runs/paired.json
```

Check `stage_reviews` for the intended prefix and retain the whole-run
denominator. Later planned calls are missing until attempted. The interaction
uses the first configuration minus the second. The substitution contrast
uses the second without guidance minus the first with guidance. See the
[analysis plan](statistical-analysis-plan.md) before interpreting either.
Budgets apply within a run. Three independent runs of these panels would
schedule 528 calls. A different run directory starts a new budget.

## Recovery, provenance and boundaries

- `run.json` freezes the directory's run label, configuration, model identifier
  and revision, reasoning and sampling settings, limits, versions, schedule
  digest, driver fingerprint and runtime. Use unique directory names. A
  record binds the prompt ID, exact text hash, contract, condition and trial.
  Only the prompt string reaches the mock method. Modes are always-a,
  abstain, mixed, invalid and timeout. No provider plugin is loaded.
- `ledger.sqlite` stores distinct committed attempts and insert-only raw
  results. Digests bind the canonical response envelope to its call ID.
  The original response string, including whitespace, is preserved.
  Missing token usage, reasoning usage, latency and estimated or measured
  dollar costs are null. Mocks do not manufacture measurements. There
  are no automatic retries and every retry history is empty.
- A reservation commits before dispatch. Ctrl-C can leave a reserved slot
  with no reply. This counts as interrupted and failed. Resume skips it.
  The budget counts failures and interrupted attempts. A reserved call
  might never have reached a provider. This conservative policy prevents
  duplicate dispatch. It does not guarantee eventual delivery. Pause with
  `--stop-after N` to bound **additional** reservations this invocation.
  A zero budget records a completely missing schedule.
- Re-run the same command with `--resume`, preserving directory, budget,
  flags, driver, runtime, prompt bytes and model configuration. Repeated
  resume after completion does nothing. File locks exclude concurrent
  writers. A corrupt or partially initialised ledger should be archived
  for inspection. Never repair it by deleting attempts or editing replies.
  An exhausted run cannot silently grow its budget. Replay validates
  existing records without dispatching. After a sudden system-level
  failure preserve any SQLite recovery files with the database.
- SQL constraints, triggers, file exclusivity and pinned inputs are local
  integrity checks. An owner with arbitrary write access can replace a
  database or the code. There is no remote exactly-once protocol, model
  sandbox, secure signing or payment integration. For any future provider,
  require separate review of privacy, idempotency, cost limits and explicit
  retry accounting. Never retry because of answer quality.

## Independent review and the boundary before Phase 3A

1. Have a human reviewer work through the existing [blinded Phase 2B
   worksheet](phase2b-review/README.md) and independently inspect matched
   pairs. Repository merges and automated validation do not replace this.
2. For Phase 2C give a separate reviewer only the `phase2c-blind.md`
   worksheet generated above. It covers 18 disjoint sites in shuffled
   order with opaque prompt IDs. Ask them to enumerate admissible meanings, identify unsupported
   choices, compute both rule totals where applicable and flag ambiguous
   wording. Include stable, reversal, conflict, missing status, missing
   numeric key and unit controls. Reveal the inventory only after recording
   their conclusions. Match each ID to the corresponding line of
   `private/inventory.jsonl` and `private/answers.jsonl` after review.
   Adjudicate discrepancies and retain dissent.
3. Review the [selection leakage](phase2c-results.md), stopping triggers,
   operational thresholds and local resource budget. Decide if the
   supplied-policy panel is suitable for feasibility. Keep the hidden
   and probe panels diagnostic. A future confirmation requires new cases.
4. The inspected machine reports Apple M4 Pro, arm64, 24 GiB unified memory.
   A possible first candidate is one fixed small 3–8B class instruct model
   with a 4-bit local build. Its raw parameter payload alone would be about
   1.5–4 GB decimal. Metadata, buffers, context cache and the operating
   system add substantial memory. No runtime, weights, memory fit or speed
   were tested. Choose an authorised model and licence, revision and file
   digest, local runtime and build, quantisation, chat template, context,
   output cap and decoding seed before acquisition or inference.
5. In a separately authorised Phase 3A implement one offline text-only
   adapter. Disable external traffic, tools, prior history and silent
   truncation. Preflight every exact chat template with its tokenizer,
   reserve output space and test memory and latency on disposable
   development inputs. Freeze wall-time, memory, request and retry limits.
   Start with one configuration, one trial and at most 96 supplied calls.
   Check failures and headroom before proceeding. No inference, downloads
   or automatic progression are authorised by the Phase 2C software.
