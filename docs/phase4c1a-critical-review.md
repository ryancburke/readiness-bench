# Phase 4C.1a · What is worth running?

**Close the design iteration. Keep inference on hold.** The next useful work is independent interpretation of the existing worksheets and a technical rehearsal. I would decline the 14,016-call run as a test of whether a more capable model saves preparation costs. A smaller, separately approved comparison could still tell us whether the same business facts in L4 help these four local configurations compared with L2.

This is a technical review of the [locked amendment](phase4c1a-lock.md) at `b148df6`. The [decision](phase4c1a-evidence/decision.json) stands, including both flags and a generation budget of zero. The [new audit](../tests/phase4c1a_review_audit.py) and [counts](phase4c1a-review.json) are post-design checks on exposed synthetic cases. No new model results or human judgements enter the review. The only historical observations used for capacity planning are request sizes and timings.

## What the two installation flags mean

The [lock](phase4c1a-lock.md) called for a decisive failure of the named incomplete procedure in each applicable block. For installation it specified assuming a shared asset and **also counting** a procedure that chooses the remaining holder. The [audit](../tests/phase4c1a_challenges.py) applied the decisive-failure test to both. The distinction matters. All 20 primary mechanism-by-block checks pass, while the stronger interpretation flags both direct and family-mediated coverage. These are two occurrences of one structural limitation.

For these removals, both sites qualify. Before the loss let the two net values be H > L > 0. Removing an asset worth d from the leader leaves H − d versus L. The winner switches precisely when d > H − L. In that case the winner **must** be the remaining holder. Equality would require REVIEW and is absent here. Removing value from the lower site cannot make it win. While both sites hold the asset the second procedure uses numerical ranking, so it gets the first side right too. Redrawing two-site portfolios under these constraints cannot produce the requested failure on a switch.

The distinction between **a change of winner** and **a change of action** is important. The lock says different required action. A loss exactly equal to the margin would create a positive tie, change the action to REVIEW and defeat the holder rule. The existing tie is created through downtime, so credit belongs to the value test. Counting it here would change the experiment. The stronger criterion is meaningful in a wider design and unmet in this one.

| Comparison | Target switches | Assume both hold it, both actions right | Pick remaining holder, both actions right |
|---|---:|---:|---:|
| Leader loses shared link | 12/12 | 0/12 | 12/12 |
| Lower site loses shared link | 0/12 | 12/12 | 12/12 |
| Boosted leader loses shared link | 0/12 | 12/12 | 0/12 |
| All three pairs right for the same portfolio | — | **0/12** | **0/12** |

Both procedures get 24/36 pairs right and fail in opposite ways. For portfolio 1 the loss is £2,916. B falls from £1,757 to −£1,159 against A at £1,756. In the boosted example B falls from £4,673 to £1,757 and still wins. The boosted case cancels the loss exactly on **every** portfolio. It is an effective counterexample with an artificial margin pattern. The lower-site loss is weak evidence from the action alone. Ignoring links while doing everything else correctly still gives 48/60 actions across the five installation states, but only 48/120 supplemental benefit answers across the two views.

**Adjudication proposed for independent review.** Preserve the failed criterion and report both procedures. Allow a future descriptive study to ask whether actions and amounts track both losses and invariances. Show all three pairs jointly per portfolio as an additional diagnostic, with the original pair results alongside. Withdraw any claim that these pairs verify general asset resolution. This interpretation needs an explicit record in a new study decision. It does not convert the archived hold into a pass.

## Certification has three informative action changes

In the 24 publication delays, the selected basis and quantities change every time. Only three decisions change. Editing the superseded basis instead changes neither quantities nor actions in the other 24 comparisons. The sham is useful for detecting reliance on an irrelevant record. It supplies no additional decision reversal.

| Block and rule | Changed / delayed | Factory and correct transition | Pairs solved without checking publication, including six shams |
|---|---:|---|---:|
| Dispatch ALL | 1/6 | 17, B → A | 11/12 |
| Dispatch NORMAL | 1/6 | 20, B → A | 11/12 |
| Calendar ALL | 1/6 | 31, A → B | 11/12 |
| Calendar NORMAL | 0/6 | No reversal | 12/12 |

A reader that always uses the revision with the second-earliest start, with all unrelated work correct, gets **69/72 actions** and 45/48 pairs right. It gets 96/144 authority-and-basis answers and 96/144 quantity answers correct. All 48 late probes of each kind are wrong. Even a perfect improvement on the three missed actions adds only 4.17 percentage points across these 72 states. This illustrates how averaging dilutes the signal. Keep the predeclared scores separate.

The three switches appear as 48 paired contrasts across two views, two questions and four configurations. They still come from **three factories**. Factory 31 alone supplies both the sole calendar reversal and the sole A → B transition. Of the 2,000 [fixed paired resamples](../readiness_bench/phase4c1/analysis.py), 664 omit factory 31 and 55 omit all three decisive factories. A conditional cell without a reversal is undefined. Show the three transitions individually, basis and quantity errors on all units, and the unchanged cases separately. Avoid ranking configurations on certification, estimating a calendar effect or increasing precision by counting presentations as replications.

## Why even a perfect run would leave a question open

The [previous shortcut](phase4c1a-review.md) now fails on many supplement prompts. I tested two other simplifications using one public input at a time. Both exploit known features of this generator. All remaining operations use exact arithmetic and the independent records reader.

* **Revision selection.** Sort by start date. Use the second row unless it was published after the report day, then use the first. Ignore every certification status, expiry and subsequent candidate. This reproduces the applicable basis in all 168 factory states.
* **Asset selection.** Count live links per site without looking at the linked asset IDs. Assume each primary is installed. Include the third asset whenever the count reaches two. This yields the right values in all 288 portfolio states. Even dropping the entire link table and assuming both have the third asset yields 276/288 actions, with 252/288 complete sets of admissible outcomes correct.

Together the two simplified selectors reproduce the requested answers **and all reference worlds for 3,312/3,312 records prompts**, including amounts, eligibility, authority and Site order controls. The 192 prepared-figure prompts do not use those relations and are excluded. [Masking tests](../tests/test_phase4c1a_review.py) check that the excluded fields can be hidden on the supplement. No reference, case ID or other prompt enters the calculation.

This is an existence proof. It tells us nothing about the frequency with which a model uses either shortcut. Matching even the intermediate values cannot establish the use of general certification or installation rules. Conversely, poor performance could reflect calculation, wording, output format or reading order. Comparing paired presentation outcomes remains legitimate. Stop searching for more counterexamples on this development draw. For confirmation, use fresh templates in which status matters independently of date rank, and distinct assets with the same live link count can lead to different values and decisions.

## What 14,016 calls buy

The [original design](phase4c1-design.md) has 12 factories and 12 portfolios. The extra 10,752 requests add **zero new units**. Across the two schedules there are 7,296 direct decisions in the main presentations, 576 original diagnostic prompts, 4,416 additional component questions and 1,728 order controls. The 312 underlying comparisons reuse anchors. Each task still has six units per generator block. These repeats help locate a failure and test sensitivity. They cannot buy new business contexts, identify a capability gradient or establish a low adverse-event rate.

| Planning option | Calls per configuration | All four | Native input tokens | Mean seconds available per request |
|---|---:|---:|---:|---:|
| Original 4C.1 alone | 816 | 3,264 | 2,739,172 | 13.235 |
| Focused proposal below | 2,064 | 8,256 | 6,721,256 | 5.233 |
| Both complete archives | 3,504 | 14,016 | 11,935,296 | 3.082 |

**Recommendation if the purpose is exploratory.** Cost a single, separately versioned 8,256-call design before committing to any generation. It keeps all 3,264 original calls, all 1,728 order controls, and every new direct and component prompt for the six certification states (1,920) and five installation states (1,344, including the covered eligibility probe). Both phrasings and views stay wherever defined. Each of the four configurations gets exactly the same texts and retains its original role. Keep the 4C.1 analysis on its own denominator. Keep this diagnostic evidence separate.

This would save 5,760 calls and 5,214,040 input tokens. It would forgo complete supplemental coverage of plant authority, missing and contested rules, identity, tariff, pending coverage, incomplete registers and value. Some of those comparisons already exist on original cases. Their original limits remain. In particular a design focused on these two issues would not support claims about all the other shortcuts. The choice of focus follows inspection of synthetic features and the review questions. It is exploratory. The original alone is cheaper but leaves a known reader perfect on all 768 original records prompts and omits the independent order checks. Only a specific need to diagnose **every** family warrants reconsidering the full expense.

The smaller option is a planning calculation. Neither schedule has been edited or approved. If adopted, commit the scope, exact IDs, dependencies, estimands, order, ceilings and failure policy **before any generation**. Never collect the core, inspect scores and then decide whether to add the rest. If the sole objective is the original investment claim, I would spend none of this budget on a claim of confirmation.

### Can this Mac run it within the proposed limits?

The time column divides 10,800 seconds per configuration by the slot count. It must include overhead. One isolated worker at a time gives at most twelve hours for four blocks if each uses its full allowance. Even at exactly three seconds per slot, the full design leaves just **288 seconds per block** for all other work. The proposed 90 seconds per request and 12 GiB per worker remain independent limits.

| Configuration | Full schedule input tokens per wall second required | Focused option required | Historical input tokens per second of logged request time | Maximum historical input / output in that example |
|---|---:|---:|---:|---:|
| Qwen3 4B | 274.55 | 154.56 | 697.52 | 545 / 2 |
| Qwen3 14B | 275.85 | 155.32 | 216.67 | 549 / 4 |
| Gemma 3 12B | 276.71 | 155.87 | 229.74 | 361 / 5 |
| Qwen3.5 9B | 278.00 | 156.59 | 277.23 | 103 / 2 |

The [rate calculation](phase4c1a-review.json) sums historical inputs and divides by summed request latency for the same revisions in 3B, 3E and 4C.0. It excludes time outside those requests. Prompt processing can become more efficient with length, while longer outputs and sustained use can slow collection. Three historical examples are below the full schedule's required average. These comparisons flag risk. No historical timing here validates either budget.

**Output limits could selectively hurt late publication.** The largest wrapped input plus the 96-token reserve is 1,094 of 2,048. The historical [9B worker](../readiness_bench/phase4c0/worker9.py) accepts only 32. The [14B](../readiness_bench/comparison/worker14.py) and [Gemma](../readiness_bench/phase3e/worker.py) interfaces accept 32 or 128. A reserve in a design file cannot change a worker.

With the four archived tokenizers, 12 supplemental reference strings per configuration already require 32 tokens before a stop token. All are quantity probes on factories 6, 21 and 44 under delayed publication, both rules and both views. That is **12 of 48 late quantity prompts** and zero live or sham prompts at this boundary. It affects different units from the three action reversals. A cap of 32 can leave no space for an explicit stop or extra whitespace. This is a risk of differential censoring, with no observed truncation evidence. Validate a common cap, finish reasons and scoring on deliberately short, exact-boundary and over-limit examples. Preserve the raw answer and reason even on failure.

## When to move to inference

| Decision | Evidence required | Status |
|---|---|---|
| Stop developing these examples | One fixed construction audit, errors disclosed, no redraw | **Now.** Retain both flags. Do not start another generator cycle. |
| Accept a narrow scientific question | Independently record the installation interpretation, certification limits, selected scope, known shortcuts and historical qualification failure | Proposed here, pending independent decision |
| Validate human interpretation | Independent blinded readings of both worksheet sets, documented discrepancies and resolution of material ones | Zero recorded returns |
| Rehearse collection offline | Verified snapshots, wrappers, fixed caps, isolated worker interface, ledger and complete paired reporting with synthetic failures | Open. The existing [rehearsal](../readiness_bench/phase4c1a/rehearsal.py) accepts mock answers only and pools order effects by axis |
| First generated tokens | Separate permission and a capped technical preflight on disjoint, unscored inputs after the preceding checks | No permission. No benchmark responses in the preflight |
| First benchmark call | Preflight demonstrates resource feasibility on all four systems and the precise frozen run receives explicit approval | On hold |

**Work that can proceed in parallel.** Use the [original](phase4c1-replay.md) and [supplemental](phase4c1a-replay.md) guides. The aim is two independent readings per version, eight readers across four forms for each set. Use one form per person per set and keep the two sets separate. The sets use disjoint units. Record partial coverage, missing submissions and dissent. Do not substitute volunteers to improve agreement. Only anonymous worksheets and blank templates should reach blinded readers, with separate permission. All new direct energy worksheet answers happen to be B. Assess expressed reasoning and treat label preference as unresolved.

For energy check “greater” versus “preferable”, ratio of totals, authority and deferral. For allocation both questions invite an award even when NONE or REVIEW is correct. “Expected” supplies no probabilities for uncertain contracts. Resolve whether readers infer expected profit or apply the written policy. The latter is the reference. Any unresolved material dispute about meaning, leakage or a key keeps collection on hold.

In parallel, test the future collector without loading weights. Require input-only envelopes and fresh contexts, no tools or network, exact historical revisions, greedy non-thinking settings and seed 31001. Reconcile every token stream. Test reservation before dispatch, interruption, duplicates, partial blocks, cap finishes, invalid outputs, unavailability and one-to-one recomputation of every planned contrast. Keep Site-order effects separate from prepared-table columns. Report severe transitions by admissible world, with gains and losses in each direction.

Before any preflight, specify its own call budget, input-length and output-length mix, memory measurements and time decision rule. Include sustained work, the longest inputs and full output allowance. Require an upper planning time including startup, logging and a declared safety allowance below the block limit for **each** configuration. A brief smoke test alone cannot establish sustained speed. Permit no scoring, prompt tuning, substitutions or implicit time extensions. Stop on any breach, preserve failures and withhold the substantive comparison for incomplete collection. No retries, top-ups or early looks at outcomes. Stop again after the approved schedule.

## What would answer the business question?

The [historical screen](phase4c0-results.md) required both models to reach 7/8. Qwen3 4B reached 5/8 and Qwen3.5 9B reached 1/8. Leave the failed comparison closed. Retain the 4B baseline, retired 14B diagnostic, Gemma transfer check and failed 9B challenger if conducting exploratory work. Their parameter counts and screen histories cannot stand in for independently measured capability.

**A useful first measurement.** L2 already provides typed fields, rules, relationships, ownership and detailed calculations. L4 reorganises the paths and metric into a catalogue entry. The records stay the same. Both use goal-only guidance, and the token positions shift slightly. Under the [original analysis](phase4c1-analysis.md) estimate the L4 minus L2 change separately for each configuration, task and wording. Compare that change with 4B's and directly compare each configuration at L2 with 4B at L4. Keep both views, all failures, adverse transitions and headroom visible. If wording reverses the direction, withhold an overall direction. Small gains can occur when a system already succeeds, when both views fail, or when neither requires the intended relation.

**A different evidential standard for investment.** For example, a system scoring poorly at both levels could have a smaller L4 gain than the baseline and still be unusable. To say a business can safely invest less, define a reference workflow and require a candidate with lighter preparation to meet an absolute quality target, action-specific harm ceilings and a justified noninferiority margin with adequate precision. Compare lifecycle costs at declared volumes only for qualifying workflows. Include upfront integration, ongoing governance, serving and reasoning, deterministic computation, human review and the cost of mistakes. No such decision limits, operating frequencies, coverage probabilities or measured prices were supplied here.

The [protocol](../PROTOCOL.md) still specifies the lightweight versus flagship **guidance** contrast with policy supplied, averaged across the two layouts. This design cannot estimate that contrast. For the broader hypothesis freeze capability selection independently of readiness outcomes, control inference effort, and use fresh, adequately powered units and held-out templates. Separate changing access to the same facts from improving data quality or supplying missing knowledge. Cross preparation with guidance. Test actual catalogue or graph retrieval and a deterministic service separately from displaying text about joins. An ontology or knowledge graph investment has yet to be tested here. A successful local pilot could inform that design without qualifying the best observed model or reusing its development outcomes as confirmation.

## Reproduce the review offline

From the repository root with Python 3.12 or newer. This creates a fresh local package and compares each result with the frozen evidence. The review audit does not require tokenizer packages.

~~~sh
set -eo pipefail
review=$(mktemp -d)
evidence=docs/phase4c1a-evidence
python3 -B -m readiness_bench.phase4c1 create "$review/original" | cmp - docs/phase4c1-evidence/decision.json
python3 -B -m tests.phase4c1_independent "$review/original" | cmp - docs/phase4c1-evidence/independent.json
python3 -B -m readiness_bench.phase4c1a create "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m readiness_bench.phase4c1a verify "$review/panel" | cmp - "$evidence/decision.json"
python3 -B -m tests.phase4c1a_independent "$review/panel" | cmp - "$evidence/independent.json"
python3 -B -m tests.phase4c1a_challenges "$review/panel" | cmp - "$evidence/challenges.json"
python3 -B -m tests.phase4c1a_review_audit "$review/panel" | cmp - docs/phase4c1a-review.json
python3 -B -m unittest -v tests.test_phase4c1a_review
~~~

For the full suite run `python3 -m unittest -v`. The [existing guide](phase4c1a-replay.md) includes input token recounts. The optional check below uses the original Mac's installed tokenizer packages and files, reading archived reference strings in a separate process with no model or inference worker. It verifies the 32-token boundary, including the absence of other prompt families at that length. Do not send evaluator material to a model.

~~~sh
set -eo pipefail
for pair in '4b runs/phase3a/assets/model' '14b runs/phase3b/large/model' 'gemma runs/phase3e/model' '9b runs/phase4c0/assets/model'
do
  model=${pair%% *}
  runtime=runs/phase3a/assets/venv/bin/python
  if [ "$model" = 9b ]
  then
    runtime=runs/phase4c0/assets/venv/bin/python
  fi
  "$runtime" -I -B - "$model" "${pair#* }/tokenizer.json" "$review" <<'PY'
import hashlib, json, sys, tokenizers
from pathlib import Path
name, path, root = sys.argv[1:]
spec = json.loads(Path("readiness_bench/phase4c1/design.json").read_bytes())["models"][name]
worker = json.loads(Path(spec["source"]).read_bytes())["worker"]
raw = Path(path).read_bytes()
assert hashlib.sha256(raw).hexdigest() == worker["files_sha256"]["tokenizer.json"]
assert tokenizers.__version__ == worker["runtime"]["tokenizers"]
tok = tokenizers.Tokenizer.from_str(raw.decode())
tok.no_truncation()
tok.no_padding()
for package, maximum, count in (("original", 31, 0), ("panel", 32, 12)):
    keys = list(map(json.loads, (Path(root)/package/"private/key.jsonl").read_bytes().splitlines()))
    sizes = [len(tok.encode(k["expected"], add_special_tokens=False).ids) for k in keys]
    boundary = [k for k, n in zip(keys, sizes, strict=True) if n >= 32]
    assert max(sizes) == maximum and len(boundary) == count
    assert all(k["kind"] == "amounts" and k["state"].startswith("late_") for k in boundary)
    if count:
        assert {k["site"] for k in boundary} == {6, 21, 44}
    print(name, package, maximum, count)
PY
done
~~~
