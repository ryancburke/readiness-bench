# Readiness Bench

A Decision Layer experiment on how much guidance different models need to make the same business decision.

## Start here

Open this folder in Codex. Ask it to follow FIRST_TASK.md. Python 3.11+ is sufficient for the starter. From this directory run

    python3 -m unittest -v
    python3 benchmark.py

The second command prints eight synthetic model inputs. No model is called. The tests validate the fixture and scoring logic only.

## Inspect the counterexample

Two lines each have a normal run and a changeover. Counting all runs makes A the higher energy user per kg (0.50 versus 0.30). Excluding changeovers makes B higher (0.40 versus 0.20). Either convention is possible. Without the policy, choosing a line is unjustified.

The fixture crosses layout, policy availability and procedural guidance. Each combination starts a fresh conversation in a future model run. See PROTOCOL.md for the inference plan.

## Roadmap

1. Offline pilot generator, independent reference answers and replay runner in FIRST_TASK.md.
2. Review information equivalence, score validity and pilot difficulty before model integration.
3. Add a local inference adapter, then optional commercial adapters with explicit budgets.
4. Freeze a held-out evaluation plan, run paired comparisons and publish reproducible findings.

No licence or publication decision has been made. Keep evaluation keys out of model context.
