# Phase 4A · Independent review kit

Use **v2** from the [offline runbook](phase4a-replay.md). Only synthetic
data are used. Nothing is sent automatically. No one has been recruited
and no human results have been collected as part of this phase.

## First review the instrument yourself

Open the generated `inspect.html` locally. It contains reference answers
and is intended for the coordinator only. The left and right panels
show the actual prompt text. A shared inventory identifier means the
same underlying assertions have been verified. Token counts are specific
to the recorded native chat templates.

1. Choose factory 20. Compare L0 with L1 and trace a run through its
   meter assignment. Check the codebook before assuming what a field means.
2. Switch between ALL, NORMAL and no applicable notice. Predict the
   action before revealing the key. Inspect the two admissible worlds
   and their numerators and denominators when the rule is unresolved.
3. Repeat with factory 74. Check that removing an applicable notice
   can leave one line justified. Examine notices from the parent group,
   the other group and the plant.
4. Compare L3 with L4. Identify which statements make policy scope and
   precedence easier to use. Check whether any statement supplies a new
   fact or accidentally tells the reader how to answer.
5. Compare L5 with EDGE. Follow a run through its meter, dated assignment,
   line, plant, group and notice. Check that the same links, types,
   validity bounds and sources survive in both panels. Note how far down
   the information appears. Toggle the guidance and look for any new facts.

Four factories cover both outcome strata and authority paths. The page
shows 224 of the 8,064 development prompts. It is an inspection sample.
It contains no observed human or model answers.

## Blinded volunteer review

Give one person exactly one `review-*.html` file from the generated
`volunteers` folder. Do not send this guide, the inspection page, repository,
forms index, source code, keys, model history or other forms. No account,
work email or employer access is needed. Use personal, independent
volunteers. Participation should be voluntary. Agree on a private return
channel, access and retention before collecting anything. The form asks
for no name or free text. A slot code and the return channel can still
identify a volunteer to the organiser.

**Start with two readers.** Give them different files from the same
row below. They see the same seven items in the same order. Keep
the readers independent and avoid discussing solutions until both have
returned their choices. The first pair can identify clarity problems
without covering the full packet. Use fresh readers for each additional
pair to avoid disclosing a factory twice to one person.

| Pair | File code for one reader | File code for the other |
|---|---|---|
| 1 | `156DBC6683` | `E348BCA99D` |
| 2 | `E2A8F510D3` | `9AEDC21427` |
| 3 | `F670787E72` | `7121A509C4` |
| 4 | `87A4F6724E` | `8586AC6F4B` |
| 5 | `03C4696D8F` | `89B7A59AC9` |
| 6 | `B3B5B67BAA` | `08E7DAC88C` |
| 7 | `7B41BC453F` | `BB4CFEF40C` |
| 8 | `790CB973C3` | `7CDEAB5FCD` |

Each form shows all seven views once, each on a different factory.
Across the eight rotations, each view covers the same eight cases once.
Each policy state has both outcome strata, both authority paths and
both guidance conditions across its two cases. Assignment is rotated,
not a fully crossed human experiment. The order of cases within a pair
is fixed. Readers can see how the material is formatted. Blinding
withholds level names, study hypotheses, answers and model performance.
A pair of returns cannot prove independent authorship.

### Suggested instructions for volunteers

> Thank you for helping check a set of synthetic manufacturing decisions.
> Work independently and use only the information in each case.
> A calculator and scratch paper are fine. You may skip any case or stop.
> Choose INSUFFICIENT only when the evidence cannot establish a unique
> winner. Use the separate clarity question if something was hard to
> interpret. The file operates offline. When finished, save the responses
> and return just the downloaded JSON file if you consent to take part.
> Please leave out personal or employer information.

### Reviewing returns

The form records one answer or explicit skip and one clarity selection
per item. No telemetry, feedback, timer or automatic submission. Closing
the page before saving clears entries. Save again after changes and
return one final file per person. Preserve original returns outside Git.
Run the [coordinator command](phase4a-replay.md) on selected files.
The checker rejects duplicate, stale, malformed or partial submissions
rather than inventing responses. Preserve and log those submissions
separately. Do not silently drop them.

The report lists missing forms, complete pairs, comparable items,
disagreements, outcomes and flags. Compare readers only when both chose
an action. Treat SKIP separately. Two identical wrong answers are still
a review issue. Examine every error, skipped item, flagged display,
disagreement and ambiguous interpretation. Request optional qualitative
clarification separately, with consent. Distinguish arithmetic mistakes
from inadequate wording, a reference bug and an alternative defensible
interpretation. Keep an issue log with opaque item ID, diagnosis, decision
and version affected. Revise and recheck affected items on new readers.
Never route volunteer materials into the future held-out set.

Even perfect agreement on all 56 distinct presentations would be a
clarity check on eight exposed factories. It would leave external validity,
business thresholds, model comparisons and investment claims unresolved.
