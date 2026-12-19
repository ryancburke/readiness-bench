# Phase 4A.1 · Which evidence must a correct decision use?

**For review.** This is an offline validity study of a synthetic instrument. We ran deterministic calculations, adverse tests and tokenizer checks. There are no new model responses, human judgements or investment estimates. [Phase 4A v2](phase4a-instrument.md) remains frozen. The new development version is `phase4a1-v1`. The next business task has not begun.

[Reproduce and review](phase4a1-replay.md) · [Design](../readiness_bench/phase4a1/design.json) · [Verified counts](phase4a1-evidence/manifest.json) · [Original protocol](../PROTOCOL.md)

## The decision we kept

> Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?

Choose A or B only when the same line wins under every admissible rule. Otherwise choose INSUFFICIENT. The lower-direction control reverses the requested comparison. This task measures applying a specified metric. A business would need separate evidence to justify using that metric to allocate money, maintenance or staff.

**Example from factory 25.** In L5, BLUE includes production and changeovers. RED covers production only. Both plant notices expire at the beginning of day 20. Both groups have two current notices each. Change only the plant's parent.

| Parent | Governing rule | A in kWh/kg | B in kWh/kg | Investigate |
|---|---|---:|---:|---|
| G2 | BLUE | 483 / 503 | 478 / 500 | A |
| G1 | RED | 229 / 365 | 340 / 395 | B |

A procedure that ignores the parent sees identical inputs after that field is removed. It cannot answer both members correctly using the same deterministic rule. Conversely, another 48 plants keep their winning line across the same change. A strategy of always switching fails those cases. A correct pair still cannot establish any particular internal reasoning process.

## What failed previously

The earlier panel made it possible to infer all line assignments from the first row. Both meters changed on the same day. Without a local override, the group with exactly one active notice revealed the supplied policy. Otherwise both rules were possible. The first listed rule always covered both statuses. A program could exploit all three regularities while still doing the arithmetic correctly.

Our [replay of those errors](phase4a1-evidence/predecessor.json) uses the frozen public grammar and reads the key only to score. A separate fault inflates A's calculated intensity by 5%. The old minimum gap of 5% of the larger intensity made that fault invisible. The original upper bound on the smaller rate was 0.95 times the larger rate. Even multiplying by 1.05 leaves the product below one.

## The new evidence

Each of 96 fresh factories has six observations, four assignments, two meters, two lines, one plant, two candidate parents and six notices. Intervals include their start and exclude their end. Resolve assignments at observation time and notices at reporting day 20. A current plant rule overrides the parent. There are two exhaustive inclusion rules, one applicable to both lines. Production is eligible in both. The inclusion of changeovers varies.

Each factory supplies eight related evidence states.

* Two inherited states differ only in parent. Each group has one or two active notices, with current counts matched across groups. The groups support different rules.
* Two direct states activate the opposing plant rule by changing one end date from 20 to 21. A further local activation introduces a plant conflict. Both parent settings occur with this conflict.
* In the remaining pair, all group notices refer to one group. Changing only the parent yields either no applicable notice or conflicting inherited notices. The correct cause differs even though the same two rules remain possible.

The unresolved cases have no hidden private policy to guess. Choosing a line can still be justified if both rules select it. Exactly half the sites have such stable winners. Each notice set contains three entries per inclusion rule. The new presentation uses counterbalanced RED and BLUE names. Their association with meaning, definition order and which parent owns the inclusive policy vary across all four winner pairs.

### Matched changes

Counts are per view with goal-only wording. They reflect expected actions. They do not measure observed behaviour.

| Single contrast | Target changes | Target stays the same |
|---|---:|---:|
| Change parent under inherited policy | 48 | 48 |
| Activate an opposing plant override | 96 | 96 |
| Activate an additional conflicting plant notice | 96 | 96 |
| Change parent when two plant rules conflict | 0 | 96 |
| Exchange missing and conflicting inherited evidence | 0 | 96 |
| Delay one meter transfer by one day | 93 | 99 |
| Exchange inclusion definitions while keeping identifiers and records fixed | 96 | 96 |
| Reverse the order of the definitions | 0 | 128 |
| Move the notice block before the observations | 0 | 128 |

The meter histories are staggered, with distinct change dates at least two days apart in the base panel. A one-day delay changes the two adjoining endpoints for the meter absent from the first assignment row. It moves exactly one physical production reading. Both meters may serve the same line simultaneously. Each reading has exactly one applicable assignment. Both lines retain eligible production. There are 48 ALL reversals by design and 45 production-only reversals in the realised transfer pairs.

The base pairs also appear with explicit instructions. The transfer and definition changes are additional goal-only cases. A goal-only subset of 16 factories, four per winner pair, covers nine presentation controls. These exchange line identifiers, rotate the answer options, reverse runs and assignments, reverse notices, request the lower rate, restore ALL/NORMAL names, recode the two aliases consistently, reverse the definition order or move notices to the front. Recoding the names preserves meaning. Reinterpreting the definitions changes meaning. The controls have separate keys and paired comparisons.

### Measure more than the chosen line

The primary action contract stays unchanged. Three independent prompts reuse the body of evidence. No prior answer or intermediate result appears in another prompt.

| Contract | Presentations | What is checked |
|---|---:|---|
| Action | 21,504 | 10,752 base, 2,688 transfer or definition interventions, 8,064 presentation controls |
| Authority | 5,376 | Correct level and inclusion rule, missing policy, group conflict or plant conflict |
| Metric | 2,772 | Eligible kWh and kg for both lines, plus Wh/kg rounded half up |
| Threshold | 2,772 | Each exact rate relative to 1 kWh/kg and the exact ranking, tie or undefined status |

The metric and threshold probes cover the four single-policy conditions plus 12 hand-specified boundary cases per view. The absolute limit of 1 kWh/kg is a synthetic measurement check with no business or regulatory significance. For an empty eligible set report zero totals, null rate and UNDEFINED comparison. Ties and empty eligible sets have their own diagnostic contract. They remain outside the original strict ranking question. Unknown codes, nonpositive measurements and broken temporal coverage are data errors.

One hand case gives A 4,000/4,001 and B 4,001/4,000. Both display as 1,000 Wh/kg. The exact answers are BELOW, ABOVE and B. Other cases include identical rates with different denominators, half-Wh rounding, exact threshold equality and one or both lines without eligible records. These fixtures reuse site histories. They do not increase the number of independent factories.

## What the software tests establish

The [generator](../readiness_bench/phase4a1/generate.py) records physical event allocations independently of the visible temporal join. The private key computes both sets of integer totals from those allocations and applies the planned authority condition. A [text reader](../readiness_bench/phase4a1/text.py) reconstructs the evidence in all seven public forms. Exact rational arithmetic and an independent SQLite query check precedence, ambiguity, both lines' totals and winners. Strict worlds also run through both frozen Phase 4A evaluators. The checks share the finite grammar and some types. A shared error in the business specification is still possible.

Across 32,424 distinct texts the build checks 4,632 graph and edge-table pairs and records 24,864 linked comparisons. The graph and edge table have identical ordered assertions. Canonical inventory digests remove aliases and presentation order. The program verifies what actually changed in the text of the principal pairs. The new seeds, material and selection rules are public development evidence. No cell is held out for confirmation.

### Deterministic procedures

These figures count the base cases once per factory and policy state. The old panel had four states per factory and the new one has eight. Comparing percentages between these different mixtures is a diagnostic of exposure to errors. It cannot estimate a performance change for any model.

| Procedure | Phase 4A v2, out of 384 | Phase 4A.1, out of 768 |
|---|---:|---:|
| Apply the full rule correctly | 384 | 768 |
| Combine the three previously perfect shortcuts | 384 | 408 |
| Infer all assignments from row one | 384 | 462 |
| Infer inherited policy from singleton counts | 384 | 672 |
| Treat the first definition as inclusive | 384 | 672 |
| Overstate A's rate by 5% | 384 | 480 |
| Ignore all policy notices | 288 | 576 |
| Use only plant notices | 336 | 672 |
| Reverse the priority of group and plant | 336 | 576 |
| Treat both authority levels as equal | 360 | 672 |

**High accuracy remains possible with bad reasoning.** Reading only plant notices causes 96 unnecessary deferrals. Treating the first definition as inclusive makes 96 wrong line selections. Both procedures score 87.5%. Reversing precedence produces 96 unsupported decisions and 96 wrong line choices. Ignoring all notices produces 192 unnecessary deferrals. These two score 75%. Keep error classes and the joint success of targeted pairs visible.

### Remaining statistical and presentation concerns

* **Selection.** The 96-site factorial crosses all six option orders, first assignment line, both winners and which policy has a near margin. Each site has one relative gap above zero and at most 3%, and another between 5% and 65%, measured against the higher rate. Realised minima are about 0.0068% and 5.04%. Very close decisions expose premature rounding and are sensitive to measurement uncertainty absent from this synthetic study.
* **Arithmetic proxies.** On an initial draw, larger total energy alone won 67 of 96 ALL cases. Forcing every proxy outcome exhausted some cells. The final sampler requires balanced success of the unweighted mean of run rates and prefers complementary energy and output cues among up to four admissible draws. Higher kWh now matches 58/96 ALL and 61/96 NORMAL. Highest single kWh matches 62/96 on each. These deliberately selected proportions say nothing about enterprise prevalence. The 32–64 proxy range is a development check, not a significance threshold.
* **Residual cues.** A [descriptive screen](phase4a1-evidence/screen.json) checks 16 categorical features and all 120 pairs on L0. It holds out one answer order at a time, keeping whole factories together. Within each evidence state the other five orders vote by matching cue values. Ties and unseen combinations get half credit. Supplied states target A versus B. Unresolved states target whether to defer. The strongest selected combinations score 60 to 63 out of 96 against 48 for a constant prediction. First status with the kg legend reaches 63 on the inclusive states. These maxima were selected among many candidates on exposed data. More complex cues, other templates and memorisation remain untested.
* **Length.** The [three offline tokenizers](phase4a1-evidence/budget.json) checked 97,272 wrapped inputs. The largest uses 1,234 tokens, leaving 718 after a 96-token reserve in a 2,048-token context. Guidance, named controls and the matched evidence interventions retain input length, including 896 notice-position pairs per tokenizer. L5 still adds 445 Qwen or 451 Gemma tokens relative to L4. The first notice also shifts. The position control tests salience within a view. It cannot identify a pure graph effect independently of length.
* **Precision.** Treat repeated views, variants and policy states as paired within site. The scorer reports separate denominators for resolvable decisions and required deferrals, both-correct pairs, invalid and missing outputs, and factories with any safety failure. For one missing-policy condition, only 48 factories require deferral. Even an idealised sample with no errors would give a one-sided 95% upper binomial bound of 6.05% under independent, identically distributed trials. Real target populations and tolerances remain unspecified.

## Decisions for review

1. Can independent readers tell the difference between a missing policy, a conflict, an undefined rate and a tie? Inspect alternatives where a changed fact should **not** change the action. Review all disagreements, unclear items and skips.
2. Is an exact ranking still the right narrow diagnostic, and are the authority, total, rate and threshold questions understandable on their own? The new precision requirements could cause a floor. A model failing to format six numbers would need a separate format check before any inference study.
3. Which residual cues need fresh templates and independent generators? Freeze the future sample, selection rules, paired estimands and acceptable error rates before evidence collection. There is no statistical certification here.
4. The original question about model capability substituting for enterprise investment remains open. Even L0 has a codebook and complete dated evidence. L4 documents a rule and L5 serialises a small graph in text. This phase cannot price a governed service, identify the value of a graph engine or rank actual investment choices. Review this instrument before adding operational decisions, costs or new workflows.
