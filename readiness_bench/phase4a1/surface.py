"""Descriptive cue screen. Each fold holds out complete factories by answer order."""

from collections import Counter, defaultdict
from itertools import combinations

from ..phase4a.domain import ABSTAIN
from .diagnostics import require
from .generate import ORDERS, STATES
from .text import decode


def cues(text: str, decoder=decode, additional=None):
    """Categorical features of one public L0 form. No energy or kg values."""
    case = decoder(text)
    parsed = case.parsed
    f = parsed.facts
    move = f.assignments[0]
    active = [n for n in f.notices if n.start <= f.report < n.end]
    labels = dict(zip(("ALL", "NORMAL"), parsed.names))
    header = text.split("\nRuns\n")[1].splitlines()[0]
    return parsed.order, dict(parent=f.parent, first_line=move.line, first_meter=move.meter,
                              first_period=move.start == 1, first_run_meter=f.runs[0].meter,
                              first_status=f.runs[0].status, first_notice_scope=f.notices[0].scope,
                              first_notice_label=labels[f.notices[0].rule],
                              active_count=len(active), first_current_scope=active[0].scope,
                              first_current_label=labels[active[0].rule],
                              definition_order=case.reversed_rules, inclusive_label=parsed.names[0],
                              code_order=header.split()[-1], status_legend="P=production" in text,
                              unit_legend="MFG_OP_QTY_03=output_kg" in text,
                              **(additional(f) if additional else {}))


def screen(panel, *, decoder=decode, additional=None, size=96):
    grouped = defaultdict(list)
    for p, k in panel:
        if (k["view"], k["task"], k["variant"], k["guidance"]) != ("L0", "action", "base", "goal"):
            continue
        order, features = cues(p["prompt"], decoder, additional)
        target = k["expected"] == ("A" if k["state"] in STATES[:4] else ABSTAIN)
        grouped[k["state"]].append((order, features, target))
    results = {}
    for state in STATES:
        data = grouped[state]
        require(Counter((order, y) for order, _, y in data) ==
                {(order, y): size//12 for order in ORDERS for y in (True, False)}, "unbalanced cue fold")
        fields = sorted(data[0][1])
        scores = []
        for width in (1, 2):
            for subset in combinations(fields, width):
                # Signed counts from the other five orders. Majority response,
                # with half credit at ties or on an unseen feature combination.
                all_rows, by_fold = Counter(), Counter()
                rows = [(fold, tuple(features[f] for f in subset), 1 if y else -1) for fold, features, y in data]
                for fold, signature, sign in rows:
                    all_rows[signature] += sign
                    by_fold[fold, signature] += sign
                hits = 0
                for fold, signature, sign in rows:
                    vote = (all_rows[signature] - by_fold[fold, signature])*sign
                    hits += 1 if vote > 0 else 0.5 if vote == 0 else 0
                scores.append((hits, subset))
        peak = max(n for n, _ in scores)
        results[state] = dict(target="line A" if state in STATES[:4] else "defer",
                              rules_screened=len(scores), **{f"peak_equivalent_hits_of_{size}": peak},
                              peak_cues=[names for n, names in scores if n == peak])
    return dict(purpose="post hoc, selected maxima on exposed synthetic cases",
                folds="leave one of six option orders out", states=results)
