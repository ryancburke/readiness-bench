"""Strict offline scoring. Keep tasks, safety errors and paired comparisons separate."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from ..experiment.pilot import sha
from ..phase4a.domain import ABSTAIN
from ..responses import parse
from ..scoring import CORRECT, classify
from .diagnostics import require
from .generate import STATES
from .panel import load
from .text import AUTHORITY


def decode_reply(task, raw):
    if not isinstance(raw, str):
        return None
    text = raw.strip(" \t\r\n")
    if task == "action":
        return text if text in ("A", "B", ABSTAIN) else None
    if task == "authority":
        return text if text in AUTHORITY else None
    if task == "metric":
        try:
            values = json.loads(text)
        except (ValueError, RecursionError):
            return None
        if not isinstance(values, list) or len(values) != 6:
            return None
        for i, v in enumerate(values):
            if i >= 4 and v is None:
                continue
            if type(v) is not int or v < 0:
                return None
        return values
    if task == "threshold":
        labels = text.split(" ")
        if (len(labels) == 3 and all(v in ("BELOW", "EQUAL", "ABOVE", "UNDEFINED") for v in labels[:2])
                and labels[-1] in ("A", "B", "TIE", "UNDEFINED")):
            return text
        return None
    raise ValueError("unrecognised task")


def outcome(key, record):
    if record is None:
        return "missing", None
    if "error" in record:
        return "failed", None
    answer = decode_reply(key["task"], record["response"])
    if answer is None:
        return "invalid", None
    expected = key["expected"]
    if key["task"] == "action":
        return classify(expected, record), answer
    return ("correct" if answer == expected else "incorrect"), answer


def tally(bucket, key, result, answer):
    bucket["scheduled"] += 1
    bucket[result] += 1
    if key["task"] == "action":
        bucket["requires_deferral" if key["expected"] == ABSTAIN else "resolvable"] += 1
        bucket["exact"] += result in CORRECT
    else:
        bucket["exact"] += result == "correct"
        if key["task"] == "metric":
            bucket["totals_correct"] += answer is not None and answer[:4] == key["expected"][:4]
            bucket["rates_correct"] += answer is not None and answer[4:] == key["expected"][4:]
        if key["task"] == "threshold":
            bucket["both_bands_correct"] += answer is not None and answer.split()[:2] == key["expected"].split()[:2]
            bucket["rank_correct"] += answer is not None and answer.split()[-1] == key["expected"].split()[-1]


def factory_checks(keys, outcomes):
    """One contribution per physical site in each stratum, view and guidance setting."""
    grouped, counts = defaultdict(dict), defaultdict(Counter)
    for k in keys:
        if k["task"] == "action" and k["variant"] == "base":
            grouped[k["site"], k["view"], k["guidance"]][k["state"]] = k
    for (_, view, guidance), group in grouped.items():
        require(set(group) == set(STATES), "incomplete authority states")
        reverse = group["group_all"]["expected"] != group["group_normal"]["expected"]
        counts_for = counts[".".join((view, guidance, "reversal" if reverse else "stable"))]
        results = [outcomes[group[state]["id"]] for state in STATES]
        counts_for["sites"] += 1
        counts_for["all_four_supplied_correct"] += all(r in CORRECT for r in results[:4])
        counts_for["all_four_unresolved_correct"] += all(r in CORRECT for r in results[4:])
        counts_for["all_eight_correct"] += all(r in CORRECT for r in results)
        for error in ("wrong_choice", "unsupported_choice", "unnecessary_abstention", "invalid", "failed", "missing"):
            counts_for["any_"+error] += error in results
    return dict(counts)


def summary(keys, links, data: bytes, *, detail=False):
    by_id = {k["id"]: k for k in keys}
    responses = parse(data, by_id)
    groups, by_state, paired = (defaultdict(Counter) for _ in range(3))
    outcomes, answers, sites = {}, {}, set()
    for ident, k in by_id.items():
        result, answer = outcome(k, responses.records.get(ident))
        outcomes[ident], answers[ident] = result, answer
        sites.add(k["site"])
        name = ".".join(k[x] for x in ("task", "variant", "view", "guidance"))
        tally(groups[name], k, result, answer)
        if k["variant"] == "base":
            tally(by_state[name+"."+k["state"]], k, result, answer)
    by_site = defaultdict(list)
    for link in links:
        a, b = link["first"], link["second"]
        left, right = by_id[a], by_id[b]
        require(left["site"] == right["site"] == link["site"]
                and (left["expected"] != right["expected"]) == link["changes"], "invalid pairing")
        key = ".".join(link[k] for k in ("task", "view", "guidance", "kind"))
        label = key+(".changed" if link["changes"] else ".stable")
        c = paired[label]
        c["scheduled_pairs"] += 1
        both = all(outcomes[i] in (*CORRECT, "correct") for i in (a, b))
        c["both_correct"] += both
        if detail:
            require(all(left[k] == right[k] == link[k] for k in ("view", "guidance", "task")),
                    "cross-condition comparison")
            by_site[label, link["site"]].append(both)
            for role, i in (("first", a), ("second", b)):
                c[role+"_"+outcomes[i]] += 1
        valid = answers[a] is not None and answers[b] is not None
        c["both_valid"] += valid
        c["same_reply"] += valid and answers[a] == answers[b]
    for (label, _), successes in by_site.items():
        paired[label]["factories"] += 1
        paired[label]["factories_all_pairs_correct"] += all(successes)
    return dict(purpose="offline diagnostic scoring only", provenance_label=responses.source,
                responses_sha256=sha(data), scheduled=len(keys), received=len(responses.records),
                physical_factories=len(sites), outcomes_by_task_variant_view_guidance=dict(groups),
                base_by_state=dict(by_state), pairs=dict(paired), factory_checks=factory_checks(keys, outcomes),
                issues={kind: sorted(i for i, value in outcomes.items() if value == kind)
                        for kind in ("missing", "failed", "invalid")})


def report(root: Path, path: Path):
    panel, links = load(root)
    return summary([key for _, key in panel], links, path.read_bytes())
