"""Exact actions and paired, equally site-weighted contrasts on a fixed schedule."""

import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from .artifacts import Answer, verify
from .prompts import CONDITIONS
from .reference import ABSTAIN, ACTIONS
from .responses import parse

CORRECT = ("correct_choice", "correct_abstention")
INCOMPLETE = ("failed", "missing")
OUTCOMES = (*CORRECT, "wrong_choice", "unsupported_choice", "unnecessary_abstention",
            "invalid", *INCOMPLETE)

Outcomes = dict[str, str]
Pair = tuple[int, str, str]  # site, off ID, on ID


def classify(expected: str, record: dict | None) -> str:
    if record is None:
        return "missing"
    if "error" in record:
        return "failed"
    value = record["response"]
    action = value.strip(" \t\r\n") if isinstance(value, str) else ""
    if action not in ACTIONS:
        return "invalid"
    if action == expected:
        return "correct_abstention" if action == ABSTAIN else "correct_choice"
    if expected == ABSTAIN:
        return "unsupported_choice"
    return "unnecessary_abstention" if action == ABSTAIN else "wrong_choice"


def _counts(keys: list[Answer], outcomes: Outcomes) -> dict:
    counts = Counter(outcomes[k.id] for k in keys)
    correct = sum(counts[name] for name in CORRECT)
    ambiguous = sum(k.expected == ABSTAIN for k in keys)
    return {
        "scheduled": len(keys),
        "completed": len(keys) - counts["failed"] - counts["missing"],
        "ambiguous": ambiguous,
        "solvable": len(keys) - ambiguous,
        "correct": correct,
        "success_pct": round(100 * correct / len(keys), 6),
        **{name: counts[name] for name in OUTCOMES},
    }


def _pairs(keys: list[Answer], factor: str, supplied: bool | None) -> list[Pair]:
    """Match within site on every factor other than the one being changed."""
    cells = defaultdict(dict)
    for k in keys:
        if supplied is not None and k.supplied != supplied:
            continue
        flags = {"layout": k.layout == "descriptive", "policy": k.supplied, "guidance": k.guided}
        on = flags.pop(factor)
        cells[(k.site, *flags.values())][on] = k.id
    return [(site, ids[False], ids[True]) for (site, *_), ids in cells.items()]


def _endpoint(pairs: list[Pair], outcomes: Outcomes, index: int) -> float:
    # First average available layouts/variants within each site, then average sites.
    by_site = defaultdict(list)
    for pair in pairs:
        by_site[pair[0]].append(int(outcomes[pair[index]] in CORRECT))
    return 100 * mean(mean(scores) for scores in by_site.values())


def _estimate(pairs: list[Pair], first: Outcomes, second: Outcomes | None) -> dict | None:
    if not pairs:
        return None
    sites = len({site for site, _, _ in pairs})
    off, on = _endpoint(pairs, first, 1), _endpoint(pairs, first, 2)
    if second is None:
        return {"sites": sites, "off_pct": round(off, 6), "on_pct": round(on, 6),
                "gain_pp": round(on - off, 6)}
    other_gain = _endpoint(pairs, second, 2) - _endpoint(pairs, second, 1)
    return {"sites": sites, "first_gain_pp": round(on - off, 6),
            "second_gain_pp": round(other_gain, 6),
            "difference_pp": round(on - off - other_gain, 6)}


def _paired(pairs: list[Pair], first: Outcomes, second: Outcomes | None = None) -> dict:
    complete = [
        pair for pair in pairs
        if all(first[rid] not in INCOMPLETE and
               (second is None or second[rid] not in INCOMPLETE) for rid in pair[1:])
    ]
    return {
        "scheduled_pairs": len(pairs),
        "complete_pairs": len(complete),
        "incomplete_pairs": len(pairs) - len(complete),
        "all_scheduled": _estimate(pairs, first, second),
        "completed_only": _estimate(complete, first, second),
    }


def _groups(keys: list[Answer]) -> dict[str, list[Answer]]:
    return {"all": keys, **{s: [k for k in keys if k.stratum == s] for s in ("reversal", "stable")}}


def _single(keys: list[Answer], path: Path) -> tuple[dict, Outcomes]:
    data = path.read_bytes()
    responses = parse(data, {k.id for k in keys})
    outcomes = {k.id: classify(k.expected, responses.records.get(k.id)) for k in keys}
    groups = _groups(keys)
    conditions = []
    for group in ("reversal", "stable"):
        for layout, supplied, guided in CONDITIONS:
            cell = [k for k in groups[group] if (k.layout, k.supplied, k.guided)
                    == (layout, supplied, guided)]
            conditions.append({"stratum": group, "layout": layout, "supplied": supplied,
                               "guided": guided, **_counts(cell, outcomes)})
    contrasts = {
        "guidance_supplied": ("guidance", True),
        "guidance_withheld": ("guidance", False),
        "layout_supplied": ("layout", True),
        "layout_withheld": ("layout", False),
        "policy_supplied_minus_withheld": ("policy", None),
    }
    return {
        "source": responses.source,
        "responses_sha256": hashlib.sha256(data).hexdigest(),
        "counts": {name: _counts(group, outcomes) for name, group in groups.items()},
        "conditions": conditions,
        "issues": {kind: sorted(rid for rid, state in outcomes.items() if state == kind)
                   for kind in ("missing", "failed", "invalid")},
        "paired": {
            name: {label: _paired(_pairs(group, factor, supplied), outcomes)
                   for label, (factor, supplied) in contrasts.items()}
            for name, group in groups.items()
        },
    }, outcomes


def score(directory: Path, responses: Path, compare: Path | None = None) -> dict:
    keys = list(verify(directory).values())
    first_report, first = _single(keys, responses)
    report = {
        "version": "score-v1",
        "manifest_sha256": hashlib.sha256((directory / "manifest.json").read_bytes()).hexdigest(),
        "first": first_report,
    }
    if compare is not None:
        second_report, second = _single(keys, compare)
        report["second"] = second_report
        report["guidance_supplied_first_minus_second"] = {
            group: _paired(_pairs(cells, "guidance", True), first, second)
            for group, cells in _groups(keys).items()
        }
    return report
