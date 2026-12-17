# Pilot protocol v0.1 • design draft

## Question

For a fixed business decision, does procedural guidance change success more for a lightweight model than for a frontier model? Separately, what happens when the same facts are organised more clearly or a decisive rule is unavailable?

## Design

Treat L0–L5 as possible future demonstration bundles. Use a crossed design first so that a single improvement can be attributed to a specific change.

| Factor | Off | On |
| --- | --- | --- |
| Layout | Coded CSV with key | Descriptive table with equivalent facts |
| Policy | Local inclusion rule withheld | Local inclusion rule supplied |
| Guidance | Goal and metric definition | Same goal plus computational steps |

Each site supplies every combination. A fixed, public list of two admissible policies appears in all conditions. Both lines have eligible runs under either rule. If the rule is hidden and the winner differs across policies, the correct action is INSUFFICIENT. If both agree, return that line. This distinguishes warranted uncertainty from blanket abstention. The initial fixture only covers a reversal.

## Primary comparison

Select and freeze a lightweight and a flagship model configuration before observing their results. Prefer a within-family pair. For each model and each site with policy supplied, subtract unguided from guided exact-action success, averaging over layouts and repeated trials within site. The primary contrast is the mean of lightweight gains minus flagship gains, in percentage points. Positive values indicate a larger gain for the lightweight configuration. Report baseline success and remaining headroom alongside gains. A ceiling can mask an effect.

Define “requires less” separately using a pre-agreed minimum acceptable success rate and maximum unsafe-choice rate. Report the least guidance meeting both with uncertainty bounds, or inconclusive. Set these thresholds before confirmatory runs. Small gains alone cannot establish adequacy.

## Secondary outcomes and controls

Report layout effects, correct abstention on ambiguous cases, unnecessary abstention on solvable cases, unsupported choices and invalid responses. Count invalid responses as unsuccessful. Report transport failures separately and show all-scheduled success plus completed-pair sensitivity. Record exact model snapshots, decoding and reasoning settings, token counts, latency, retries and costs. Use fresh contexts, randomised order, identical output contracts and no tools. Inspect token-length differences and test length-matched controls before attributing gains to structure alone.

Use paired site-level resampling for exploratory 95% intervals, keeping repeated calls and variants together. Thirty sites from one generator test feasibility only. They cannot establish general enterprise performance. Before confirmation, freeze scoring, thresholds, model selection, independent held-out templates, sample size and analysis code. Never tune on held-out results. No results exist yet.
