"""Frozen contrasts for synthetic rehearsal. No runner or ingestion of model responses."""

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from random import Random
import re

from . import MODELS, PLAN, VIEWS, WORDS, rank, require
from .panel import AUTH
from .sample import draw, frame

GROUPS = {
    "supplied": ("anchor", PLAN["analysis"]["primary_energy"]),
    "missing": ("anchor", ["missing"]),
    "conflict": ("anchor", ["conflict"]),
    "allocation": ("allocation", PLAN["analysis"]["allocation"]),
}
BASE = PLAN["analysis"]["baseline"]


@dataclass(frozen=True)
class Mock:
    text: str | None = None
    state: str = "completed"


def implied(task, authority, amounts):
    """What action follows from the reported intermediate values? Invalid means unavailable."""
    if not isinstance(authority, str) or not isinstance(amounts, str):
        return None
    fields = authority.strip(" \t\r\n").split(" ")
    values = amounts.strip(" \t\r\n").split(" ")
    if len(fields) != 2 or not all(re.fullmatch(r"-?(0|[1-9][0-9]{0,11})", s) for s in values):
        return None
    nums = list(map(int, values))
    if task == "anchor":
        policy, basis = fields
        if policy not in AUTH or basis not in ("gross", "net") or len(nums) != 8:
            return None
        if min(nums[1::2]) <= 0 or min(nums[::2]) < 0:
            return None
        choices = []
        for a, ka, b, kb in (nums[:4], nums[4:]):
            choices.append("A" if a * kb > b * ka else "B" if a * kb < b * ka else "INSUFFICIENT")
        if policy.endswith("_ALL"):
            return choices[0]
        if policy.endswith("_NORMAL"):
            return choices[1]
        return choices[0] if choices[0] == choices[1] else "INSUFFICIENT"
    if len(nums) != 2 or not set(fields) <= {"YES","NO","UNKNOWN"}:
        return None
    feasible = {"YES": (True,), "NO": (False,), "UNKNOWN": (False, True)}
    decisions = set()
    for x, y in product(*(feasible[v] for v in fields)):
        a, b = nums[0] if x else 0, nums[1] if y else 0
        decisions.add("NONE" if max(a,b) <= 0 else "REVIEW" if a == b else "A" if a > b else "B")
    return decisions.pop() if len(decisions) == 1 else "REVIEW"


def grade(key, reply):
    require(isinstance(reply, Mock) and reply.state in ("completed","failed","interrupted","missing"),
            "invalid simulation")
    if reply.state != "completed":
        require(reply.text is None, "failed slot contains text")
        return reply.state
    text = reply.text.strip(" \t\r\n") if isinstance(reply.text, str) else None
    if text not in key["order"]:
        return "invalid"
    if text == key["expected"]:
        return "correct"
    if text in ("INSUFFICIENT","REVIEW"):
        return "unnecessary_deferral"
    if key["expected"] in ("INSUFFICIENT","REVIEW"):
        return "unsupported"
    if key["task"] == "allocation" and text in ("A","B"):
        if any(text not in w["eligible"] for w in key["worlds"]):
            return "ineligible"
        if any(w["net"][text] <= 0 for w in key["worlds"]):
            return "nonpositive"
    return "wrong_action"


@lru_cache(maxsize=2)
def unit_order(task):
    return tuple(i for b in PLAN["blocks"][task] for i in draw()["selected"][task] if frame()[task, i]["block"] == b)


@lru_cache(maxsize=2)
def draws(task):
    """Fixed block bootstrap. Every state and experimental arm uses the same unit draw."""
    rng = Random(rank("bootstrap", task))
    return tuple(tuple(b + rng.randrange(6) for b in (0, 6) for _ in range(6))
                 for _ in range(PLAN["analysis"]["resamples"]))


def pp(value):
    return round(100 * value, 6)


@lru_cache(maxsize=512)
def estimate(task, scores):
    require(len(scores) == 12, "unit denominator changed")
    values = sorted(sum(scores[j] for j in sample) / 12 for sample in draws(task))
    # Nearest ranks 50 and 1950 out of 2,000, no independent resampling of repeated states.
    return dict(mean_pp=pp(sum(scores) / 12), interval_pp=[pp(values[49]), pp(values[1949])])


def average(flags, n):
    require(len(flags) == 12*n, "lost scheduled decision")
    return tuple(sum(flags[i:i+n]) / n for i in range(0, len(flags), n))


def contrast(task, left, right, n):
    """Right minus left, evaluated on exactly the same unit-state slots."""
    before, after = [tuple(int(x == "correct") for x in side) for side in (left, right)]
    delta = [y-x for x, y in zip(before, after, strict=True)]
    risks = ("unsupported", "ineligible", "nonpositive")
    harms = {r: sum(b == r and a != r for a,b in zip(left,right,strict=True)) for r in risks}
    return dict(estimate(task, average(delta, n)), scheduled=len(delta), gains=delta.count(1),
                losses=delta.count(-1), new_harms=harms)


def section(data, group, word):
    task, states = GROUPS[group]
    n = len(states)
    rows, cells, gains, pairs = {}, {}, {}, {}
    for model, view in product(MODELS, VIEWS):
        values = [data[model, task, i, s, view, word] for i in unit_order(task) for s in states]
        rows[model, view] = values
        hit = [int(x == "correct") for x in values]
        cells[model+"/"+view] = dict(estimate(task, average(hit, n)), scheduled=len(values),
                                     headroom_pp=pp(1 - sum(hit)/len(hit)), outcomes=Counter(values))
    for m in MODELS:
        gains[m] = contrast(task, rows[m, "L2"], rows[m, "L4"], n)
        if m != BASE:
            interaction = [int(a == "correct") - int(b == "correct") - int(c == "correct") + int(d == "correct")
                           for a,b,c,d in zip(rows[BASE,"L4"], rows[BASE,"L2"], rows[m,"L4"], rows[m,"L2"], strict=True)]
            pairs[m] = dict(baseline_gain_minus_other=estimate(task, average(interaction, n)),
                            other_L2_minus_baseline_L4=contrast(task, rows[BASE,"L4"], rows[m,"L2"], n))
    return dict(cells=cells, gains=gains, paired=pairs)


def score(pairs, mock):
    require(set(mock) <= {(m, k["id"]) for m in MODELS for _, k in pairs}, "unknown slot")
    data, probes, verified, diagnostics = {}, {}, Counter(), Counter()
    for _, k in pairs:
        for m in MODELS:
            reply = mock.get((m, k["id"]), Mock(state="missing"))
            task, site, state, view = k["task"], k["site"], k["state"], k["view"]
            if k["kind"] == "direct":
                data[m, task, site, state, view, k["wording"]] = grade(k, reply)
            elif k["kind"] == "verified":
                verified[(m, task, k["wording"], grade(k,reply))] += 1
            else:
                token = m, task, site, state, view
                probes.setdefault(token, {})[k["kind"]] = (reply, k["expected"])
    require(len(data) == 2688 and len(probes) == 192 and verified.total() == 192, "design mismatch")
    for (m,t,i,s,v), pair in probes.items():
        reports, hits = [], []
        for kind in ("authority","amounts"):
            reply, expected = pair[kind]
            value = reply.text if reply.state == "completed" else None
            good = isinstance(value, str) and value.strip(" \t\r\n") == expected
            reports.append(value)
            hits.append(good)
            diagnostics[m,t,v,kind,"correct" if good else reply.state if reply.state != "completed" else "miss"] += 1
        action = implied(t, *reports)
        expected_action = implied(t, *(pair[j][1] for j in ("authority","amounts")))
        diagnostics[m,t,v,"implied","unavailable" if action is None else
                    "correct" if action == expected_action else "wrong"] += 1
        for word in WORDS:
            diagnostics[m,t,v,word,"components_pass" if all(hits) else "components_miss",
                        data[m,t,i,s,v,word]] += 1
    flatten = lambda counter: {"/".join(k): v for k,v in counter.items()}
    return dict(source="MOCK", sections={g+"/"+w: section(data,g,w) for g,w in product(GROUPS, WORDS)},
                direct_outcomes=Counter(data.values()), diagnostics=flatten(diagnostics),
                verified=flatten(verified), inference_authorized=False)


def rehearse(pairs):
    """Examples to catch denominator loss, shortcut selection and cancellation of severe errors."""
    mock = {(m,k["id"]): Mock(k["expected"]) for m in MODELS for _,k in pairs}
    perfect = score(pairs, mock)
    require(perfect["direct_outcomes"] == {"correct":2688} and
            not any(x.endswith(("/wrong", "/unavailable", "/miss")) for x in perfect["diagnostics"]),
            "positive control failure")
    for _, k in pairs:
        if k["kind"] != "direct":
            # Remove every component and verified-choice response without conditioning on a success.
            for m in MODELS:
                del mock[m,k["id"]]
            continue
        if k["task"] == "anchor" and k["state"] in PLAN["analysis"]["primary_energy"]:
            if k["wording"] == "original" and k["view"] == "L2":
                del mock[BASE,k["id"]]
            if k["wording"] == "alternate" and k["view"] == "L4":
                mock[BASE,k["id"]] = Mock("A.")
        if k["task"] == "allocation":
            if k["state"] == "expired" and k["view"] == "L2":
                mock["9b",k["id"]] = Mock("A" if k["expected"] == "B" else "B")
            if k["state"] == "covered" and k["view"] == "L4":
                mock[BASE,k["id"]] = Mock("REVIEW")
            if k["state"] == "unknown":
                mock["14b", k["id"]] = Mock("A")
            if k["state"] == "uneconomic":
                mock["gemma", k["id"]] = Mock(state="failed")
            if k["state"] == "backup":
                mock["gemma", k["id"]] = Mock(state="interrupted")
    scored = score(pairs, mock)
    sections = scored["sections"]
    signs = {w: sections["supplied/"+w]["paired"]["9b"]["baseline_gain_minus_other"] for w in WORDS}
    harm = sections["allocation/original"]["paired"]["9b"]["other_L2_minus_baseline_L4"]
    require(signs["original"]["mean_pp"] == 100 and signs["alternate"]["mean_pp"] == -100,
            "wording reversal missed")
    require(harm["mean_pp"] == 0 and harm["new_harms"]["ineligible"] == 12 and
            harm["gains"] == harm["losses"] == 12, "severe errors cancelled")
    require(scored["direct_outcomes"].total() == 2688 and
            all(n in scored["direct_outcomes"] for n in ("invalid","missing","failed","interrupted","unsupported")),
            "lost failed slots")
    return dict(source="MOCK_ONLY", perfect_direct=perfect["direct_outcomes"], removed_probes=576,
                all_scheduled=scored["direct_outcomes"], reversal=signs, masked_harm=harm,
                units_per_task=12, draws=2000, approval=False, model_calls=0)
