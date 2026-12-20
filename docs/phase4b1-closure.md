# Phase 4B.1 closed · Baseline and comparison decision

**Phase 4B.1 is closed.** Keep Qwen3 4B Instruct 2507 as the historical baseline. Retire the tested Qwen3 14B non-thinking configuration from the proposed primary comparison. Keep both sets of results, including the baseline's miss. The [Phase 4C proposal](phase4c-proposal.md) is for review. No new model installation, inference or substitution claim follows from closure.

## Apply the original rule

The [frozen plan](phase4b1-plan.md) requires at least seven of eight complete plain energy tables for **each** model. One table requires all four higher/lower and A-first/B-first answers correct. The generic wording is diagnostic. The two panels contain different numbers and keep separate denominators.

| Configuration | Phase 4B energy | Phase 4B.1 energy | Phase 4B.1 generic | Continuing role |
|---|---:|---:|---:|---|
| Qwen3 4B Instruct 2507, MLX 4-bit | 7/8 | 6/8 | 8/8 | Frozen historical baseline, eligibility unstable |
| Qwen3 14B, MLX 4-bit, non-thinking | 2/8 | 3/8 | 8/8 | Archived failed comparator |
| Gemma 3 12B Instruct, MLX 4-bit | 6/8 | Unscheduled | Unscheduled | Earlier transfer check only |

A baseline supplies a fixed point of comparison. The 4B result does not establish a reliable business reference. Do not retry until it passes or choose a more favourable historical panel. The former 14B/L2 versus 4B/L4 substitution in the [Phase 4A.4 design](../readiness_bench/phase4a4/design.json) remains an archived proposal. Replacing the model would change that comparison and needs a new, explicit specification.

Both Qwens repeated their Phase 4B energy call scores on fresh numbers. The 4B model got 30/32, with its two errors now spread across two tables. The 14B model got 23/32 and missed every higher request where B was correct in Phase 4B.1. All 11 errors disappeared under generic wording. The metric definition, domain language, header and qualification changed together. The same numbers, token lengths and answer orders do not isolate any one of these changes. Neither panel varied readiness levels.

## What stays fixed

The baseline is `mlx-community/Qwen3-4B-Instruct-2507-4bit`, revision `50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b`. Preserve the [runtime and sampling record](phase4b1-evidence/4b/run.json), [input and worker hashes](../readiness_bench/phase4b1/pins.json) and native template. Keep the 14B and Gemma archives accessible. No historical key, score, threshold, model installation or benchmark code changed as part of this decision.

| Record | Evidence |
|---|---|
| Phase 4B · 288 recorded calls | [Findings](phase4b-results.md) · [Paired scores](phase4b-evidence/comparison.json) · [Replay](phase4b-replay.md) |
| Phase 4B.1 · 128 recorded calls | [Findings](phase4b1-results.md) · [Paired scores](phase4b1-evidence/comparison.json) · [Independent count](phase4b1-evidence/independent.json) · [Replay](phase4b1-replay.md) |

Closure is based on `85260efb2dd9076a07409bdd35bd82f9d034412d`. Python 3.12 and 3.15 reproduced both archived comparisons from regenerated schedules. The separate readers reproduced both sets of counts. All five original ledgers passed SQLite integrity and pairing checks. Every one of the 416 reservations has a recorded response. The closure added zero model calls.

All 316 tests passed with `python3 -m unittest -v`. The local preservation check covers 5,507 prior run files, including 26 ledger files. It excludes model assets, virtual environments, caches, symlinks, system metadata and the new check directory. The [pending human review and risk limitations](phase4a4-critical-review.md) still apply.
