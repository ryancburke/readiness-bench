# Blinded Phase 3F review

This guide is for the organizer. Give each volunteer one HTML file.
The worksheet contains its own instructions. Keep the guide, report,
other forms and evaluator files out of the invitation.

## Prepare and distribute

From the repository root, choose a new destination under `runs/`.

```sh
python3 -m readiness_bench.phase3f worksheets runs/review-3f-forms
```

The result is 12 standalone files, `F01.html` to `F12.html`. No model,
account or internet connection is needed. The files are generated from
verified synthetic inputs and contain no reference answers, study
outcomes or tracking code. Generate again with a fresh directory to
reproduce the same files.

- Recruit people independently of work. Do not use any company systems
  or data. No one has been contacted as part of this phase.
- Assign one form per person using a shuffled list prepared in advance.
  For four reviewers, use F01, F02, F03 and F04 in random order so all
  four presentation styles are represented. For 12, use each form once.
  Keep partial reviews as descriptive feedback.
- Ask participants to open the saved file in a browser. They may use
  scratch paper and a calculator. Each person completes 12 cases in
  one presentation style to limit learning from the instructions in
  the guided version. Each factory appears once on a form.
- The participant selects a response in each case and can flag unclear
  wording or data. The save button downloads a JSON file containing
  the form code, choices and flags. No automatic upload occurs. Closing
  the tab before saving can lose answers. Ask volunteers to return only
  that file through a private channel they choose. An email address or
  other identifying metadata can still be visible to the recipient.
- Ask after completion which fields seemed missing, how the volunteer
  interpreted the rate placeholders, and what would change under the
  other rule. Avoid showing earlier answers or model results first.

A possible invitation follows.

> I'm testing whether a short set of synthetic production decisions is
> clear enough to use in an independent research project. Would you be
> willing to try 12 cases on your own and flag anything confusing?
> The worksheet runs in your browser offline and asks for no personal
> details. Please use only the displayed information. A calculator and
> scratch paper are fine. Participation is optional.

## Check a returned file locally

Store each returned file separately under ignored local storage.
Use the actual file name with this command.

```sh
python3 -m readiness_bench.phase3f check-sheet runs/review-3f-returns/responses-F01.json
```

The scorer checks the form code, response count, allowed actions and
boolean flags. It rejects malformed records and extra fields. It
prints outcome counts and the positions flagged as unclear.
A response hash identifies identical files, which can occur naturally.
Never silently discard a response or count an identical submission as
another independent reviewer without checking.

## Design and limitations

Across four views (named raw, named rates, compact and guided) the
same 12 factories receive three rotations of the local rules. Each
form has four ALL, four NORMAL and four UNKNOWN cases, with two cases
requiring abstention and five wins per line. Each answer order occurs
twice. The first line is balanced. The contents make the presentation
style visible. Blinding concerns answers, experimental labels, model
performance and the hypothesis.

Use this exercise to check clarity and identify ambiguous text.
Volunteers are a convenience sample. They may have different skills
and access to a calculator. Their responses are clustered by person
and factory. Keep them separate from model results and do not infer
a human performance standard from the exercise.
