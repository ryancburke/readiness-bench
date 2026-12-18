# Phase 3E · Cross-family replication on the frozen Phase 3D panel

Recorded before Gemma generation. Starting commit
`782ae81e89a88b7c9a1435ac5ec53c9acfe21f62`. The question remains whether
more capable models can reach equivalent business decision performance with
less preparation, semantic enrichment or guidance. This exploratory
replication tests whether the patterns seen for two Qwen configurations
carry over to a different family near the size of Qwen 14B. Selection
followed the Qwen results. Model size, training, tokenizer, template and
quantization vary together. This cannot identify an intelligence effect.

## Frozen inputs and execution

Reuse the [public interface schedule](../readiness_bench/comparison/panel.py),
the entire [Phase 3D design](phase3d-plan.md) and its existing reference,
counterbalancing, ordering, scoring and site-level analysis unchanged.
The Qwen archives are read-only and identified by their original digests.
Human review is still pending. No new Qwen calls.

Use only the text weights of [Gemma 3 12B Instruct MLX 4-bit](https://huggingface.co/mlx-community/gemma-3-text-12b-it-4bit/tree/83eda451975103fff6f11e97bf75cd0f1c61af2c).
[Snapshot and input pins](../readiness_bench/phase3e/pins.json) bind
all nine files, the isolated worker, ordered chat receipts and baselines.
Check size and SHA-256 for each file before loading. Use the existing
pinned MLX environment, Metal, greedy decoding, seed 31001, 2,048-token
context, one fresh native user turn and the model generation prefix.
Check one BOS, round-trip text and native stops 1 and 106. No system
instructions, tools, prior conversation, prompt cache reuse or retries.
Network and project reads are denied in the worker except the required
local assets and scratch. A canary checks file isolation. Encode first,
validate all receipts independently and compare again on each generation.

The tokenizer-only check before generation found 352–361 input tokens
on Phase 3D. Named minus coded, resolved minus raw, NORMAL minus ALL
and each alternate presentation minus base are exactly zero tokens.
The rates treatment removes four tokens and UNKNOWN adds one. These
are possible confounds for Gemma. No padding or rewriting is allowed.

1. Run 60 calibration calls (five variants of 12 controls, 32 or 128
   output tokens each) followed by the 12 original shipping swaps (32).
   Examine all five arms. Keep the existing last-32 screen of 12 valid
   natural stops, 3/3 copies and at least 2/3 simple comparisons. Flag
   2/6 or worse on the last-32 ratios as a possible floor. Flag any
   unavailable swap response, a constant decisive letter or fewer than
   three physically consistent decisive pairs. Report both-correct
   pairs separately from consistency and score ambiguous abstentions.
2. Review and archive the checks first. Behavioural warnings qualify the
   interpretation of the exploratory run. No selection, retuning or
   exclusion based on them. Then run all 1,296 frozen calls, 32 output
   tokens each, including 864 base and 432 sensitivity calls. Total
   maximum 1,368 generations, no disposable probes. Use fresh,
   write-once ledgers, a 12 GiB worker guard, 90 seconds per request,
   30 minutes for checks and 90 minutes for the panel after preflight.
   The latter gives headroom for a different architecture without
   changing the per-request budget. Stop on technical failure, identity,
   isolation or receipt drift. Retain all scheduled states and invalid
   outputs. Keep inference separate from offline scoring.

## Interpretation

Report correct, wrong, unnecessary abstention and invalid counts under
supplied policies. On unknown rules distinguish stable from reversal
sites. Inspect unsupported choices, paired reversal success, all-three
success, letter frequencies, physical choices under swaps, option and
evidence order sensitivity. Compare the same 48 sites with each frozen
Qwen configuration. The eight sensitivity sites remain a subset.

Reuse all 43 Phase 3D contrasts twice. Within-cell differences are
Gemma minus Qwen. Interactions are Qwen gains minus Gemma gains.
Substitution is Gemma coded raw minus Qwen named rates, policies
supplied. Use the same 2,000 stratified whole-site bootstrap draws,
seed 23002. Report headroom, sign changes and any constant intervals.
These are descriptive intervals across synthetic sites with unadjusted
multiplicity. Repeated presentations and policy twins are dependent.
No adequacy, equivalence, cost or safety margins have been agreed.
Do not infer returns to a knowledge graph, procedural intervention,
frontier model or deployment from this panel. Stop for review.
