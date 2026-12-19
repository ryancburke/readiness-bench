# Phase 3A · local feasibility protocol

This is a prospective, exploratory run on the Phase 2C development panel.
The project owner requested that human review proceed in parallel. This
changes the timing of the earlier review gate for this single pilot only.
No volunteer validation has been inferred from software checks. Keep
the packets blind, record discrepancies against the original version and
mark any affected result disputed. Do not repair a prompt, replace a
response or reselect cases using this run. Any correction needs a new
version and a clearly separated follow-up.

## Scope frozen before looking at responses

Use [phase3a-v1](../readiness_bench/local/phase3a-v1.json) with the pinned
Phase 2C manifest and exact shuffled order. One local instruction model,
one configuration, one trial, 24 sites, both layouts and both guidance
levels, supplied policy only. The ceiling is 96 scored attempts, plus
one disposable, non-business preflight generation. Tokenisation is
permitted for the full input schedule before generation. No hidden or
opposite policy, ambiguity, ladder, extra trials, tools or second model.
No outside inference. The candidate is a 4-bit local build of
Qwen3-4B-Instruct-2507, selected for hardware feasibility and a plain
non-thinking response contract. Pin the source revision, weight and
template digests, runtime and platform before dispatch. No model switching
or decoding optimisation after seeing model output.

Use one fresh user message per call with the model's native chat template.
No custom system message, previous turns, prefix reuse across prompts,
structured decoding, forced label, answer lookup or extraction from prose.
Greedy decoding, fixed seed 31001, 2,048-token context budget and at most
32 output tokens. Check token lengths including all template additions
and reserve the entire output allowance. Reject truncation of an input.
A generation reaching the cap must retain the exact partial text and be
flagged. Do not request private reasoning.

Allow at most 30 minutes for the scored run, 90 seconds per request and
12 GiB worker memory budget on the 24 GiB host. One request at a time.
Stop on timeout, resource breach, prompt/configuration mismatch or loss
of isolation. Retain the reserved attempt and all unattempted slots in
the report. Preflight checks operational fitness only. Do not condition
inclusion on producing a particular answer. No paid services, automatic
retries or extension to a further panel.

## What to report

Follow the [frozen scoring and analysis plan](statistical-analysis-plan.md).
The endpoint is exact A, B or INSUFFICIENT after trimming outer ASCII
whitespace only. All 96 cases are solvable. Abstention is unnecessary.
Include invalid, failed, interrupted and absent replies as unsuccessful.
Report answer frequencies, exact successes and denominators per condition,
paired gains and losses, site-level guidance and layout effects, the
predefined bootstrap intervals and complete/valid pair sensitivities.
A single configuration cannot estimate the primary two-model interaction,
safety on ambiguous decisions, capability substitution or economic value.

Before relying on a percentage, compare with constant labels, always using
all runs and always using normal runs. A fixed rule gets 18/24 sites
correct. Report both policy groups within stable and reversal sites.
Separate action agreement from evidence about a procedure. Report totals
of input and generated tokens, latency distribution and memory observations.
Keep unmeasured reasoning, energy and monetary costs unknown.

Retain the original review triggers above 5% unavailable, both supplied
guidance groups at or below 35% success, or both at or above 95% success.
The hidden-case safety trigger is inapplicable here. Even a constant A
can evade these coarse triggers. Inspect label collapse, reversal results
and baseline agreement separately. Stop at this pilot regardless of score.
No deployment decision, release, merge or automatic expansion.
