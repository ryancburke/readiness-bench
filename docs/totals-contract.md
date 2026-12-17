# Proposed secondary endpoint · totals-v1

A correct action can conceal a calculation error. For example, take the
[original reversal](../benchmark.py). The site excludes changeovers. Reporting
101 kg instead of 100 kg for A would still imply B. An action-only score
cannot detect that error.

The [prototype](../readiness_bench/validity/totals.py) changes only the answer
instruction on a copy of the exact-action prompt. It asks for the final action
and observable totals. No explanation, private reasoning or reasoning transcript
is requested. This arm remains outside both the Phase 1 and 2A schedules.

## Contract

Return one JSON object. Use exactly one of `A`, `B` or `INSUFFICIENT` as the
action. For a supplied rule, report only its totals. If the rule is withheld,
report both admissible sets, regardless of whether the winners coincide. For
example, the original four-row reversal with the policy **withheld** admits

```json
{
  "action": "INSUFFICIENT",
  "totals": {
    "all": {
      "A": {"kg": 200, "kwh": 100},
      "B": {"kg": 200, "kwh": 60}
    },
    "exclude": {
      "A": {"kg": 100, "kwh": 20},
      "B": {"kg": 100, "kwh": 40}
    }
  }
}
```

This example belongs in the scoring documentation only. The prompt template
contains no worked answer. For each required rule the scorer checks all four
positive integer totals against the independent reference, with zero tolerance.
The grader alone receives the private site. Altering the hidden policy must
leave both the visible request and grade unchanged.

## Three independent checks

| Action against evidence | Submitted totals | Interpretation |
| --- | --- | --- |
| Correct choice | Exact | Correct action with verifiable aggregates |
| Correct choice | Inexact | Right answer despite a reporting or arithmetic error |
| Wrong choice | Exact | Error after aggregation, such as a reversed comparison |
| Wrong choice | Inexact | Both action and evidence failed |
| Choice on hidden reversal | Either | Unsupported even if it matches the site's actual rule |
| Abstention on hidden reversal | Either | Appropriate action, check both sets of totals separately |
| Abstention on a solvable case | Either | Unnecessary abstention |

Also compare the action to the **claimed** totals using exact cross products.
A tie in a claimed comparison leaves internal consistency undefined. Internal
consistency cannot turn an incorrect action into a success. Report the joint
action-by-totals table, consistency, invalid, failed and missing counts with
the complete scheduled denominator. The prototype grades a single completed
reply. A future runner must retain transport statuses outside this function.
Missing fields, extra keys, duplicate keys, unknown labels, noninteger totals
or free text yield an invalid contract with an error reason. They are never
silently repaired.

## Experimental cost of asking

Explicitly naming eligible totals can scaffold the computation. Requesting both
rules may teach the hidden-policy strategy. Longer output can alter inference
effort, timeouts, latency, cost and schema adherence. Exact totals demonstrate
agreement with the aggregates, without proving which internal method was used.
Keep the original endpoint primary. If authorized later, randomize contract
order within site and configuration, use isolated contexts and condition-specific
IDs, and pair the underlying evidence. Record token counts, budget, truncation,
latency and failures. Estimate the contract effect on action success separately
before treating joint correctness as a diagnostic. Avoid conditioning comparisons
on valid JSON alone.
