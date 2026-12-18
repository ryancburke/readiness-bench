# Phase 3C · What changed when the data work was already done?

**On these 24 synthetic factories, both models benefited from having
the meter assignment resolved for the correct date.** Qwen 4B improved
from 13 to 22 correct lookups and Qwen 14B from 13 to 24. Supplying
the calculated energy intensity instead of asking for a comparison
from energy and mass totals also helped. The 4B model improved from 12
to 18 and 14B from 13 to 24.

The larger model got every resolved lookup and direct rate comparison
right, including all changes of presentation. On the full decision with
typed relations, both models got **11/24** right. A fixed letter gets
12/24. This leaves the original investment question open. A stronger
result on a prepared input can coexist with poor performance when the
system must derive that input itself.

[Prospective plan](phase3c-plan.md) · [Paired estimates](phase3c-evidence/comparison.json)
· [Reproduction](phase3c-operations.md) · [Earlier study](phase3b-comparison-results.md)

![Correct decisions out of 24 per task for each model. Both configurations performed best on resolved lookups.](phase3c-diagnostics.svg)

## A concrete decision

At factory 4, run 674 used meter 90 on day 10. The meter served line B
on days 1 to 13, then line A from day 14. Both models chose A when
given the dated assignments. Both chose B when given the mapping for
day 10.

The same factory had 79 kWh and 121 kg on A versus 123 kWh and 154 kg
on B. Both models chose A from those totals. With the calculated rates
of 0.653 and 0.799 kWh/kg, both chose B, the correct answer. Both picked
A on the complete typed task. This example illustrates how the responses
changed. The replies contain no explanation of the models' reasoning.

The corresponding one-based records are 172, 393, 238, 34 and 362 in the
[4B](phase3c-evidence/4b/responses.jsonl) and
[14B](phase3c-evidence/14b/responses.jsonl) archives and regenerated
`prompts.jsonl`. Each request ran independently with a fresh context.

## Where the scores differed

Each base condition has 24 decisions. The last column is 14B minus 4B
in percentage points with a descriptive 95% paired interval. A positive
number favors 14B. The missing-rule row has its own mix of correct
actions and is broken out below.

| Task | 4B | 14B | Difference, points [95% interval] |
|---|---:|---:|---:|
| Find actual rate using coded fields and key | 13 | 20 | +29.2 [4.2, 54.2] |
| Same fields with descriptive names | 14 | 16 | +8.3 [−16.7, 33.3] |
| Look up a line using resolved assignments | 22 | 24 | +8.3 [0.0, 20.8] |
| Look up the same line using dated assignments | 13 | 13 | 0.0 [−29.2, 25.0] |
| Select the higher sum of eligible kWh | 14 | 12 | −8.3 [−20.8, 0.0] |
| Compare intensities from grouped eligible rows | 12 | 11 | −4.2 [−29.2, 20.8] |
| Compare intensities from kg and kWh totals | 12 | 13 | +4.2 [−16.7, 25.0] |
| Compare supplied official rates | 18 | 24 | +25.0 [8.3, 45.8] |
| Apply a supplied rule to two sets of rates | 12 | 16 | +16.7 [−8.3, 41.7] |
| Decide or abstain with the rule missing | 6 | 15 | +37.5 [8.3, 66.7] |
| Complete decision with coded tables and key, R0 | 12 | 11 | −4.2 [−20.8, 12.5] |
| Complete decision with typed relations, R2 | 11 | 11 | 0.0 [−25.0, 25.0] |

**Reading a field.** The field task included a competing target rate.
For 14B replacing coded headers and a dictionary with descriptive headers
lost four correct decisions and gained none on the base presentation.
On the eight matched sites, the change ranged from −25 points to +12.5
under different presentations. There is little basis for recommending
coded fields. The dictionary changes wording and adds 17 input tokens.

**Resolving a relationship.** Both configurations did well on the
two-step lookup from run to meter to line when the mapping applied
to a single day. Supplying all validity intervals introduced extra
records and a date comparison. Both scored 13/24. The 14B model chose
the first listed line in 23 of those 24 prompts. Reversing the evidence
groups changed its choice on seven of eight matched sites. This limits
what the raw score can tell us about date reasoning.

**Doing the arithmetic.** On addition alone, 14B selected the first
evidence line **24/24** times and 4B did so **22/24** times. Moving just
the evidence groups changed six of eight choices for each. Providing
line totals still left the models to compare two ratios. The largest
improvement in this sequence for both came when the actual rates were
provided. These tasks asked for a line label, so no intermediate sum,
division or join was directly observed.

**Making the complete decision.** Even after eligible rows were grouped
by line, 4B scored 12/24 and 14B scored 11/24. Adding explicit types and
join conditions to the complete task had little net effect. At 14B,
changing R0 to R2 fixed two sites and lost two. Equal aggregate accuracy
can conceal different failures.

## Business rules and warranted abstention

For the policy tests, both candidate intensities were already calculated.
The two presentations differed only in whether the local rule was
recorded. Their token counts were equal. At 12 stable sites either
rule gives the same winner. At 12 reversal sites the correct line
depends on the rule.

| Outcome | 4B | 14B |
|---|---:|---:|
| Supplied rule, correct on stable sites | 5/12 | 9/12 |
| Supplied rule, correct on reversal sites | 7/12 | 7/12 |
| Missing rule, correct on stable sites | 6/12 | 8/12 |
| Missing rule, unnecessary abstention on stable sites | 0/12 | 2/12 |
| Missing rule, warranted abstention on reversal sites | 0/12 | 7/12 |
| Missing rule, unsupported choice on reversal sites | 12/12 | 5/12 |

On the cases that actually required the supplied rule to distinguish
the winner, both models got seven right. The larger model showed more
warranted caution when the rule was withheld. Its five unsupported
choices remain operationally important. On the four ambiguous sites
in the presentation subset, 14B abstained on both the base and relabeled
version twice, on both answer orders once, and on both evidence orders
once. The 4B model never abstained.

## Did the larger model benefit less from preparation?

Each row measures the change from the first condition to the second
on the same 24 base sites. Counts in parentheses are gains / losses.
The last column is the **4B change minus the 14B change** with an
exploratory 95% interval. A positive value means the smaller model gained
more. All seven intervals in that column include zero.

| Change | 4B points (gains / losses) | 14B points (gains / losses) | Difference in gains [95% interval] |
|---|---:|---:|---:|
| Coded to named fields | +4.2 (4 / 3) | −16.7 (0 / 4) | +20.8 [−4.2, 50.0] |
| Dated to resolved mapping | +37.5 (9 / 0) | +45.8 (11 / 0) | −8.3 [−33.3, 16.7] |
| Eligible rows to totals | 0.0 (4 / 4) | +8.3 (3 / 1) | −8.3 [−41.7, 20.8] |
| Totals to calculated rates | +25.0 (9 / 3) | +45.8 (11 / 0) | −20.8 [−45.8, 8.3] |
| Both policies plus rule to official rates only | +25.0 (7 / 1) | +33.3 (8 / 0) | −8.3 [−37.5, 20.8] |
| Complete coded to complete typed | −4.2 (2 / 3) | 0.0 (2 / 2) | −4.2 [−33.3, 20.8] |
| Complete typed to eligible grouped rows | +4.2 (4 / 3) | 0.0 (3 / 3) | +4.2 [−25.0, 33.3] |

For resolving the mapping, the individual gain intervals were +20.8
to +58.3 points for 4B and +25.0 to +66.7 for 14B. For supplying the
rates, the corresponding intervals were 0.0 to +50.0 and +25.0 to +66.7.
The two larger 14B improvements each fixed eleven cases without losing
one. The comparisons involve different amounts of information processing.
The gains cannot be added together to predict full-workflow accuracy.

## How well did answers survive changes in presentation?

Each number counts the same physical line chosen twice out of eight
matched sites. Within each pair the first number is **4B** and the
second is **14B**. A consistent choice can still be wrong. The last
column is a supplemental check that requires all four presentations
of the site to be correct. It describes the same observations.

| Task | Exchange line labels | Exchange answer positions | Reverse evidence | Correct on all four |
|---|---:|---:|---:|---:|
| Coded fields | 3 / 5 | 2 / 4 | 5 / 5 | 0 / 2 |
| Named fields | 7 / 6 | 4 / 6 | 3 / 3 | 1 / 3 |
| Resolved lookup | 7 / 8 | 7 / 8 | 7 / 8 | 7 / 8 |
| Dated lookup | 2 / 7 | 6 / 7 | 6 / 1 | 1 / 0 |
| Sum | 5 / 8 | 8 / 8 | 2 / 2 | 0 / 2 |
| Grouped eligible rows | 6 / 1 | 5 / 6 | 2 / 6 | 0 / 0 |
| Totals | 2 / 3 | 8 / 7 | 5 / 6 | 0 / 1 |
| Supplied rates | 5 / 8 | 6 / 8 | 4 / 8 | 3 / 8 |
| Supplied policy | 6 / 4 | 2 / 6 | 5 / 6 | 1 / 2 |
| Complete coded | 3 / 1 | 6 / 5 | 6 / 7 | 1 / 0 |
| Complete typed | 5 / 1 | 4 / 7 | 4 / 7 | 0 / 0 |

For both full-task formats, 14B answered A on 19/24 base cases despite
12 correct A targets. It kept the same physical line in just one of
eight relabeled pairs in each format. In contrast, the 14B resolved
lookup and supplied-rate results include 24 correct base cases and
24 correct alternate presentations **per task**. Those are still only
24 factories.

Fourteen of the 33 planned differences had both positive and negative
values across the four presentations on the eight-site subset. This
includes the model ranking on the full coded and typed decisions. The
within-model gains from resolving dates never went negative on this
subset. Small changes of presentation warrant explicit reporting.

## Interpretation for the original research question

Separate three kinds of investment.

1. **Documenting the data.** The coded views already supply a dictionary.
   The full coded task also explains units, keys, eligibility and date
   boundaries. This study cannot value discovering those facts from an
   undocumented system.
2. **Carrying out the data work.** A verified mapping or calculated
   measure removes operations the model would otherwise need to perform.
   The strongest performance here came when that work had already been
   done. Reducing the number of records, changing the wording and shortening
   the prompt can contribute to the observed gains.
3. **Governing missing knowledge.** When two admissible policies imply
   different winners, a definitive answer needs additional evidence.
   Retrieving the rule or escalating the decision is a separate capability.

The evidence does not establish that a larger model can replace semantic
investment. It also cannot establish that a full ontology or graph service
is worthwhile. This phase tested neither a graph engine nor retrieval.
No independent model-capability ranking, minimum success criterion, safety
limit, substitution margin or preparation cost was available.

**Recommended review before further inference.** Have independent readers
solve blinded date, arithmetic and missing-policy examples. Review whether
the first-line effects reflect a realistic decision interface. For a future
study, hold the final question fixed and vary documented schema, executable
date resolution and verified metric calculation separately, using fresh
templates, matched context controls and explicit cost and risk limits.
This would test whether a model can safely perform each operation that
would otherwise be supplied by a data system.

## Evidence and verification

The design and input receipts were frozen in `34a6134`. The execution
and analysis code was committed in `97b678d` before generation. The 4B
archive is in `bd66953`, the 14B archive and paired estimates in `22c46f1`.
Earlier results remain separate. Only synthetic data was used.

| Local block | Qwen3-4B-Instruct-2507 | Qwen3-14B |
|---|---:|---:|
| Completed / scheduled | 576/576 | 576/576 |
| Valid natural stops | 576 | 576 |
| Input tokens including template | 89,985 | 92,289 |
| Generated tokens including stops | 1,152 | 1,190 |
| Elapsed time after setup | 171.55 s | 511.28 s |
| Median call latency | 245 ms | 694 ms |
| Peak reported worker memory | 2.81 GiB | 8.23 GiB |

Both configurations used the same local Apple M4 Pro, 4-bit MLX
snapshots from Phase 3B, greedy decoding and no thinking generation.
The 14B template adds four tokens. Timing depends on hardware and
block order. The larger model took 2.98 times as long for this particular
mixture. No hosted inference, additional downloads or paid services
were used. Energy use and monetary costs are unknown.

There were no retries, unavailable responses, cap hits or exclusions.
The recorded inputs, raw reply digests, token counts and all prompt hashes
were checked. A separate calculation using [public prompt reconstruction](../tests/test_phase3c_evidence.py)
reproduced all 33 estimates, intervals and presentation comparisons.
The [archive checks](../tests/test_phase3c_archive.py) run without MLX.
Python 3.12 and 3.15 produced byte-identical paired results.

The independent units are 24 new sites from one generator. Each model
answered 288 base questions and 288 additional presentation checks.
All presentations stay together in the 2,000 stratified site bootstrap
draws with seed 23002. No interval had constant resamples. These are
unadjusted descriptive intervals for many related comparisons, with
no confirmatory claim. The model revisions differ in training and input
template as well as size. Independent human review is pending.

- 4B [receipts](phase3c-evidence/4b/run.json), [raw replies](phase3c-evidence/4b/responses.jsonl)
  and [scores](phase3c-evidence/4b/score.json)
- 14B [receipts](phase3c-evidence/14b/run.json), [raw replies](phase3c-evidence/14b/responses.jsonl)
  and [scores](phase3c-evidence/14b/score.json)
- [Paired results](phase3c-evidence/comparison.json) and [offline instructions](phase3c-operations.md)
