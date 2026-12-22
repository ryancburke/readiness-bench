# Readiness Bench

**Can a bigger model make up for less data preparation?** Readiness Bench tests that question on the same decisions, with the same underlying records. It measures when a model picks the right answer, when it should ask for a missing rule and when it guesses.

[Try the factory example](https://ryanburkephd.com/projects/readiness-bench/#demo) · [Reproduce the model comparison](docs/phase3e-operations.md) · [Read the validity review](docs/phase4a3-review.md) · [Research archive](RESEARCH.md)

## A decision that can change without changing the data

Two production lines use different amounts of electricity per kilogram. Which line should the team investigate first? One plant includes batches made during product changeovers. Another excludes them.

| Illustrative records | Normal production | Changeover | All batches |
| --- | ---: | ---: | ---: |
| North | 60 kWh / 20 kg | 40 kWh / 20 kg | 100 kWh / 40 kg |
| South | 40 kWh / 20 kg | 80 kWh / 20 kg | 120 kWh / 40 kg |

Under normal production, North has the higher intensity (3 versus 2 kWh/kg). Including changeovers puts South first (3 versus 2.5 kWh/kg). **If nobody supplies the local rule, the justified answer is to ask.** On other sites both rules agree, so asking would waste a review.

This miniature example illustrates the task. The study generates its own synthetic factories and scores each answer against a separately computed reference.

## What the local models did

In a [recorded pilot](docs/phase3e-results.md), 48 synthetic factories each contributed two decisions with the policy supplied. The prepared view named the fields, matched records to lines and supplied both candidate rates.

| Configuration | View | Correct decisions |
| --- | --- | ---: |
| Gemma 3 12B | Coded raw records | 37 / 96 |
| Qwen 4B | Prepared | 57 / 96 |
| Gemma 3 12B | Prepared | 62 / 96 |

Moving from prepared Qwen 4B to raw Gemma 12B gained 12 correct answers and lost 32. Comparing the two Gemma rows holds the model fixed. Neither comparison isolates the effect of parameter count. The 96 decisions are paired within factories.

**A higher score can hide a costly error.** When both candidate rates were visible and the missing rule could reverse the answer, all three configurations tested in that diagnostic, including Qwen 14B, picked a line every time. Each should have deferred.

![Recorded local pilot showing correct decisions and unsupported choices with and without prepared rates, pooled across header formats](docs/phase3e-outcomes.svg)

The chart pools two header formats. The table above compares specific views. See the [denominators and paired intervals](docs/phase3e-results.md), [policy selection study](docs/phase3f-live-results.md) and [wording checks](docs/phase3g-results.md).

## Reproduce the checks offline

Use a fresh checkout, Python 3.12 with standard-library SQLite and a POSIX shell. No package install, model weights, credentials or network access are needed for these steps.

```sh
python3 -B -m readiness_bench.phase3d create runs/review-3e-pilot
python3 -B -m readiness_bench.phase3e stage runs/review-3e-pilot runs/review-3e-public
python3 -B -m readiness_bench.phase3e compare runs/review-3e-pilot docs/phase3e-evidence \
  --baselines docs/phase3d-evidence --controls runs/review-3e-public > runs/review-3e-pilot/comparison.json
cmp runs/review-3e-pilot/comparison.json docs/phase3e-evidence/comparison.json
```

A successful `cmp` prints nothing and exits with status 0. This verifies the saved comparison from existing recordings. Use fresh output paths for another run. The [full replay](docs/phase3e-operations.md) also checks each archive separately. Run `python3 -m unittest -v` for the offline suite.

## Why the larger study is on hold

Two deliberately flawed procedures could solve the Phase 4A.3 matched tasks while ignoring some of the business knowledge under test. Those are **software checks on a later design**. They do not measure model behaviour. Even a perfect score on those cases would leave the central question open.

- [Review the Phase 4C.2 design](docs/phase4c2-critical-review.md) and [rebuild it offline](docs/phase4c2-replay.md). The 8,256 planned requests remain on hold. The rehearsal used scripted responses.
- [Inspect the counterexamples](docs/phase4a3-review.md) and [rebuild the 19,368 reference decisions](docs/phase4a3-replay.md).
- [Review the original protocol](PROTOCOL.md) for the proposed lightweight versus frontier comparison. The local pilots cannot settle it or establish a return on investment.
- [Explore the research archive](RESEARCH.md) for prior methods, mock controls, recordings and negative results. Treat the examples and reference answers here as exposed development material. Reserve independent factories and unseen templates for confirmation.

[Data, dependencies and reuse](SCOPE.md)

## Licence

[MIT](LICENSE) covers original code only. Documentation, illustrations, datasets, answer keys, archived model replies and other research records are outside this grant. Third-party materials retain their own terms. See the [full scope](SCOPE.md#reuse).
