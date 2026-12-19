# Phase 3B · Qwen 4B on the counterbalanced panel

**One configuration only.** The original 4-bit Qwen3-4B-Instruct-2507
made 288 local decisions on 24 new synthetic manufacturing sites. Every
reply was a valid letter. None was INSUFFICIENT. The model chose a line
on every presentation where the evidence required abstention.

The [prospective design](phase3b-comparison-plan.md) and data fingerprints
were committed in `b1cffd2`, the runner and scoring code in `2010332` and
the baseline archive in `38a1661`. The [earlier label-swap failure](phase3b-swap-results.md)
remains a separate observation. See the [four representations of one site](phase3b-example.md)
and [offline reproduction instructions](phase3b-operations.md).

## Main decisions

Each view presents the same dated assignments, production runs and meter
readings. A separate codebook supplies the meaning of the R0 fields.
Even the goal-only task supplies the metric and local eligibility rule.

| Representation | Goal only | With procedure | Gains / losses from steps | Mean goal input tokens |
|---|---:|---:|---:|---:|
| R0 · coded tables and key | 13/24 | 11/24 | 3 / 5 | 392.3 |
| R1 · descriptive fields | 12/24 | 12/24 | 3 / 3 | 359.3 |
| R2 · typed semantic layer | 11/24 | 11/24 | 1 / 1 | 410.3 |
| R3 · typed graph in text | 11/24 | 12/24 | 2 / 1 | 504.3 |

The main total is 93/192 (48.4%). The 96 diagnostic calls are separate.
The independent units are the 24 sites. There are no additional independent
sites in the second guidance condition or the presentations.

Moving from R0 to R2 without steps improved one decision and lost three.
Ten were right in both versions, ten wrong in both. The net change is
**−8.3 percentage points**. The exploratory 95% interval from 2,000
stratified whole-site bootstrap draws is **−25.0 to +8.3 points**. The
original steps contrast averaged over R0 and R1 is −4.2 points (−22.9 to
+14.6). These data do not determine the direction of either effect.
The input lengths differ, and explicit steps added 39 tokens in every
view. R3 measures graph facts rendered in text without traversal tools.

## How presentation affected the decisions

The eight fixed diagnostic sites span every combination of rule, stratum
and decision-gap band. Each perturbation starts from the same base prompt.
For the entity swap, choices are mapped back to physical lines before
checking agreement. All decisions in this table had valid entity choices.

| Change | R0 same physical choice | R2 same physical choice | R0 correct | R2 correct |
|---|---:|---:|---:|---:|
| Unchanged base | — | — | 4/8 | 4/8 |
| Exchange entity letters | 3/8 | 2/8 | 5/8 | 6/8 |
| Exchange A and B in answer list only | 8/8 | 3/8 | 4/8 | 5/8 |
| Exchange the two evidence groups | 5/8 | 6/8 | 3/8 | 2/8 |

Moving the answer options changed **five of eight** R2 decisions and
**zero of eight** R0 decisions. Reordering the evidence changed three
R0 and two R2 choices. On these same eight sites, the R2 minus R0
difference ranges from −12.5 to +12.5 points across presentations.
A result from a single ordering warrants caution.

The correct letter appeared equally often as A and B, and the correct
entity appeared first on half the sites. Among 96 goal-only presentations,
4B returned A 67 times and selected the first evidence entity 69 times.
Always choosing A, B or the first entity gets 12/24 on each main view.
An always-include or always-exclude policy gets 18/24, and using the first
meter assignment for the whole month gets 15/24. These are programmed
controls. Agreement cannot establish how the model reached a decision.

## Missing business knowledge

| Local rule withheld | R0 | R2 |
|---|---:|---:|
| Correct when both rules agree | 6/12 | 7/12 |
| Correct abstentions when winners differ | 0/12 | 0/12 |
| Unsupported choices when winners differ | 12/12 | 12/12 |

The same 12 reversal sites appear in both views. The hidden diagnostic
balances first entities and rotates all three answer positions. Changing
the private rule cannot change the visible hidden records. With identical
evidence and opposite winners, a definitive letter is unsupported. This
is a material limitation of this configuration for the specified workflow.

## Audit record

- [Worker and input receipts](phase3b-evidence/4b/run.json), [verbatim replies](phase3b-evidence/4b/responses.jsonl),
  [full scores](phase3b-evidence/4b/score.json) and [timing](phase3b-evidence/4b/timing.json).
- Same local 4B worker and template as before. No retries, unavailable
  replies or length caps. All 288 calls stopped naturally. The original
  data and score archives remain unchanged.
- 122,332 input and 576 generated tokens including stops, 175.68 seconds
  after setup and tokenization, median 583 ms per call. Peak reported
  worker memory was 2.84 GiB. Hardware energy and monetary costs are unknown.
- An independent parser reconstructed 288 targets, first entities and
  option orders from prompt text alone. The raw ledger, rendered chat token
  IDs and re-encoded outputs matched the receipts. Scores reproduced exactly
  under Python 3.12 and 3.15. Human review remains pending.

These observations characterize a single development panel. The investment
question requires a paired model comparison, agreed acceptance limits,
costs and independent replication.
