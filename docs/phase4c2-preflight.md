# Proposed technical preflight · For review only

**No preflight has run. No call is authorised.** This is a separate engineering proposal. The [frozen study](phase4c2-lock.md) contains 8,256 business requests. It has no allowance for warm-up prompts or engineering probes. The offline CLI has no preflight command, native worker, model loader or live recording importer.

## Decision needed before a first generation

1. Obtain independent review of the [scope and limitations](phase4c2-review.md), the two unresolved installation flags, the reader evidence and any material disagreements. Keep the failed 7/8 qualification decision. A technical check cannot qualify a model.
2. Freeze the disjoint engineering texts, native worker code, isolation proof, token checks, telemetry, caps and time calculation in a separate reviewed version. Bind their exact digests. Any change to the frozen business study requires a new decision.
3. Obtain explicit permission for the local engineering budget alone. No benchmark request, score, model comparison, top-up or download is included. An unsuccessful or inconclusive preflight keeps the complete benchmark on hold.

## Identity and isolation

Before dispatch verify one model at a time against the exact run manifest, every model file digest, installed library versions, quantisation, processor, chat template, end-of-turn IDs and non-thinking configuration in `plan/snapshots.json`. Treat any missing file or discrepancy as a stop. The freeze replicated archived metadata only. It did not inspect weights or invoke a tokenizer.

Require an isolated worker with enforced network denial and a denied filesystem canary. The wrapper receives raw text through a narrow channel. Give it no access to the project, study files, labels, worksheets, logs, conversation or tools. Give the model a single fresh user turn. Disable prompt caching between requests, tools, downloads, sampling and hidden thinking. Use the fixed seed 31001. Check actual formatted text and exact token IDs before any generation. The old 9B interface only supports a 32-token cap. The historical 14B and Gemma interfaces take 32 or 128. A worker accepting a common 96-token cap needs separate implementation and review.

Under that later approval, independently reproduce both parent input ID streams from the archived tokenizer files and compare their whole-stream hashes. For the selected 2,064 IDs per model, compare the worker's encode-only result against each corresponding token sequence, wrapped-text hash, input length and reserved context. Bind the resulting per-ID hashes to the approved run. No scoring or decoding on a business prompt during engineering checks. Do not silently substitute a wrapper, alter a prompt, or infer token equality from the lengths here.

## Proposed budget and coverage

Use **32 unscored engineering requests per configuration**, 128 in total. This is a planning choice, open to review. Four consecutive cycles give four passes through each test type and a short check for slowdown. There is no claim of long-run stability. Include the first request. No separate warm-up or repeat on a failed slot.

| Test type | Per cycle | Per configuration | Benchmark workload represented |
|---|---:|---:|---:|
| Short context, short response | 1 | 4 | 192 verified decisions |
| Long context, short response | 3 | 12 | 1,344 record decisions including order variants |
| Long context, two labels | 1 | 4 | 216 authority or eligibility probes |
| Long context, extended numeric output | 2 | 8 | 312 quantity probes |
| Long context, deliberate output-boundary stress | 1 | 4 | Engineering only |

Use unrelated synthetic material without any business records, option sequences, reader items, holdout text or keys. Freeze the same contents and order across systems. Verify that at least one short and one long test cover each configuration's observed short and long maxima, including wrappers. Keep the total below 2,048 tokens with 96 reserved. Exercise responses both sides of 32 tokens, including a natural stop beyond the longest 32-token reference. Test a deliberate 96-token boundary in the isolated engineering channel only. Do not use any generated answer to adjust wording, cap, model membership or case selection. If the intended lengths are not observed, record insufficient coverage. Never regenerate to obtain them.

| Archived input length in tokens | Qwen3 4B | Qwen3 14B | Gemma 3 12B | Qwen3.5 9B |
|---|---:|---:|---:|---:|
| Verified | 101–131 | 105–135 | 107–134 | 108–138 |
| Direct | 761–984 | 765–988 | 773–987 | 773–994 |
| Authority or eligibility | 784–986 | 788–990 | 798–992 | 796–996 |
| Amounts | 772–988 | 776–992 | 781–993 | 783–998 |

The [prior audit](phase4c1a-critical-review.md) identified 12 reference answers per configuration at 32 tokens, all delayed-publication quantities. A 32-token limit could selectively penalise a quarter of those 48 requests. Test the normal stop, length and invalid-response paths separately. A length finish on a business request would always halt and count as unsuccessful, even if the partial string looks valid.

## Resource decision proposed for independent review

Measure end-to-end monotonic time from durable reservation through receipt persistence including worker transfer. Capture the full duration of setup, checks, closure and logging outside the per-call clock separately. Record memory peaks using both process and accelerator measures appropriate to unified memory. Enforce the larger observed peak against 12 GiB. Keep observed input, output and reasoning tokens when available, finish reason, errors and raw output. No observed price is assumed for local work.

For each of the first four test types take the slowest mean request time across the four cycles. Denote the four means in seconds by S, D, A and Q. Let H include all block overhead outside requests. Use the following conservative planning screen for each configuration.

~~~text
projected block seconds = 1.20 × (H + 192 S + 1344 D + 216 A + 312 Q)
~~~

The 20% allowance is an engineering choice. It is not a statistical guarantee. The stress requests have no business workload weight but must satisfy the resource limits. Report a separate stress sensitivity replacing Q with the larger of Q and the slowest stress duration. No pooling a slow configuration with a fast one. The benchmark allows 5.233 seconds per slot before overhead. With the proposed allowance and zero overhead the weighted average must stay below 4.361 seconds. Four cycles cannot establish a three-hour thermal profile.

**Stop and preserve every reservation** for any isolation, identity, token, resource, timing or logging breach. No retries or result-based exceptions. A deliberate length finish is expected only in the designated engineering stress cell. Require all four configurations to satisfy coverage, 90 seconds per request, memory and projected time strictly below the 10,800-second block ceiling. Report actual resource observations, uncertainty and any adverse trend separately. A technical pass still stops for review and a separate explicit decision before the first business generation.
