"""Falsification checks on public texts. No model predictions or fitted parameters."""

from collections import Counter, defaultdict
from functools import lru_cache
from itertools import permutations

from ...phase4a.diagnostics import proxies
from ...phase4a.domain import ABSTAIN, FLIP
from ...scoring import CORRECT, classify
from ..diagnostics import require, strategies
from ..generate import physical
from ..reference import Result, value
from .generate import METERS, OTHER, PLAN, VIEWS, decode


def latest(runs, meter):
    return max((r.day for r in runs if r.meter == meter and r.status == "production"), default=None)


def calendar(runs, periods, reverse_ties=False):
    """Infer the missing meter field from production days and unlabelled windows."""
    options = sorted(permutations(start for _, start, _ in periods if start > 1), reverse=reverse_ties)
    dates = max(options, key=lambda pair: sum(latest(runs, m) == d for m, d in zip(METERS, pair, strict=True)))
    if dates[0] == dates[1]:
        # A delay can synchronise two transfers. No date distinguishes their owners.
        old = next(line for line, start, _ in periods if start == 1)
        return tuple(old if (r.meter == METERS[0]) == (r.day < dates[0]) else FLIP[old] for r in runs)
    change = dict(zip(METERS, dates, strict=True))
    return tuple(next(line for line, start, end in periods
                      if (end if r.day < change[r.meter] else start) == change[r.meter]) for r in runs)


def one_row(runs, meter, line, early):
    last = {m: latest(runs, m) for m in METERS}
    return tuple(line if ((r.meter == meter) == (r.day < last[r.meter])) == early else FLIP[line] for r in runs)


def resolve(runs, lines, parent, selected):
    worlds = physical(lines, runs)
    for scope, level in (("P1", "PLANT"), (parent, "GROUP")):
        rules = {rule for owner, rule in selected if owner == scope}
        if rules:
            label = next(iter(rules)) if len(rules) == 1 else "CONFLICT"
            return Result(level+"_"+label, tuple(w for w in worlds if w.rule in rules))
    return Result("MISSING", worlds)


def answer(result, task, lower):
    if task == "action" and any(w.choice in ("UNDEFINED", "TIE") for w in result.worlds):
        return "UNRANKABLE"
    if task in ("metric", "threshold") and len(result.worlds) != 1:
        return "UNRESOLVED"
    return value(task, result, lower)


def omitted(f):
    """The review shortcut. Neither excluded field enters the prediction."""
    lines = calendar(f.runs, [(a.line, a.start, a.end) for a in f.assignments])
    active = [(n.scope, n.rule) for n in f.notices if n.end > f.report]
    return resolve(f.runs, lines, f.parent, active)


def truth_if_joined(f):
    return tuple(next(a.line for a in f.assignments if a.meter == r.meter and a.start <= r.day < a.end)
                 for r in f.runs)


@lru_cache(maxsize=16384)
def predict(f, task, reverse, lower, order):
    """Compute from decoded evidence before looking at any answer, variant or pairing."""
    lines = truth_if_joined(f)
    periods = [(a.line, a.start, a.end) for a in f.assignments]
    now = [(n.scope, n.rule) for n in f.notices if n.start <= f.report < n.end]
    end_only = [(n.scope, n.rule) for n in f.notices if n.end > f.report]
    result = resolve(f.runs, lines, f.parent, now)
    guesses = {"correct": answer(result, task, lower)}
    if task == "action":
        guesses.update(strategies(f, reverse, lower))
        guesses.update(always_A="A", always_B="B", always_defer=ABSTAIN,
                       first_option=ABSTAIN if order[0] == "I" else order[0])
        if len(result.worlds) == 1:
            for name, line in proxies(f, result.worlds[0]).items():
                guesses["proxy_"+name] = FLIP[line] if lower else line
    if task != "authority":
        guesses["calendar_end_only"] = answer(omitted(f), task, lower)
        no_meters = calendar(f.runs, periods)
        for name, allocation, active in (
            ("calendar", no_meters, now),
            ("calendar_reverse_ties", calendar(f.runs, periods, True), now),
        ):
            guesses[name] = answer(resolve(f.runs, allocation, f.parent, active), task, lower)
    if task == "action":
        a = f.assignments[0]
        partial = one_row(f.runs, a.meter, a.line, a.start == 1)
        guesses["one_row_last"] = answer(resolve(f.runs, partial, f.parent, end_only), task, lower)
    if task in ("action", "authority"):
        for name, active in (
            ("end_only", end_only),
            ("start_only", [(n.scope, n.rule) for n in f.notices if n.start <= f.report]),
            ("inclusive_end", [(n.scope, n.rule) for n in f.notices if n.start <= f.report <= n.end]),
            ("exclusive_start", [(n.scope, n.rule) for n in f.notices if n.start < f.report < n.end]),
            ("fixed_day_20", [(n.scope, n.rule) for n in f.notices if n.start <= 20 < n.end]),
        ):
            guesses[name] = answer(resolve(f.runs, lines, f.parent, active), task, lower)
    return guesses


def prior(panel):
    counts, matches = Counter(), Counter()
    for msg, key in panel:
        case = decode(msg["prompt"])
        parsed = case.parsed
        guess = answer(omitted(parsed.facts), case.task, parsed.lower)
        counts[case.task] += 1
        matches[case.task] += guess == key["expected"]
    require(matches == counts == {"action": 21504, "authority": 5376, "metric": 2772, "threshold": 2772},
            "the original omission shortcut did not reproduce")
    return dict(purpose="v1 calendar and end-only procedure", scheduled=counts, exact=matches)


# These omissions leave a procedure unable to discriminate the designated change.
# Equal priority still sees the new local notice, but incorrectly reports ambiguity.
GUARDS = {
    "parent": ("singleton", "combined", "plant_only", "no_notices", "always_A", "always_B",
               "always_defer", "first_option", "proxy_first_assignment"),
    "expiry": ("parent_first", "equal_priority", "inclusive_end", "start_only"),
    "transfer": ("first_assignment", "one_row_last"),
    "reinterpret": ("first_rule",),
    "meter_ids": ("calendar", "calendar_reverse_ties", "calendar_end_only"),
    "start_duplicate": ("end_only", "exclusive_start"),
    "start_sole": ("end_only", "exclusive_start", "calendar_end_only"),
    "start_opposing": ("end_only", "exclusive_start", "calendar_end_only"),
    "start_local": ("end_only", "exclusive_start", "calendar_end_only"),
    "report_day": ("fixed_day_20",),
}
ARITHMETIC = ("A_rate_high_5pct", "early_rounding", "proxy_mean_of_ratios", "proxy_total_kwh",
              "proxy_smallest_kg", "proxy_max_kwh")


def methods(task, kind):
    if task == "action":
        return GUARDS[kind] + (ARITHMETIC if kind == "parent" else ())
    if task == "authority":
        return tuple(m for m in GUARDS[kind] if m in
                     ("inclusive_end", "start_only", "fixed_day_20", "end_only", "exclusive_start"))
    return GUARDS[kind] if kind == "meter_ids" else ()


def enforce(task, kind, method, changed, count):
    require(count["pairs"] > 0, "missing guard")
    if changed:
        if method in ARITHMETIC:
            require(count["both_correct"] < count["pairs"], f"{method} escaped {kind}")
        else:
            require(count["both_correct"] == 0, f"{method} escaped {kind}")
            if method != "equal_priority":
                require(count["same_prediction"] == count["pairs"], f"{method} saw the omitted field")
        if (task, kind, method) == ("action", "start_sole", "end_only"):
            require(count["unsupported_choice"] == count["pairs"], "no unsafe sole-notice witness")


def recover_ids(first_meter, periods):
    """Residual redundancy under this two-meter, two-window design.

    A row's internal endpoint identifies the other row in the same history
    when transfers are distinct. A shared endpoint leaves more than one pairing.
    """
    boundaries = [end if start == 1 else start for start, end in periods]
    if len(set(boundaries)) != 2:
        return None
    return tuple(first_meter if t == boundaries[0] else OTHER[first_meter] for t in boundaries)


def audit(panel, links):
    """Score each view/guidance independently. Publish one copy of identical per-view counts."""
    predictions, expected = {}, {}
    base, residual = defaultdict(Counter), defaultdict(Counter)
    for msg, key in panel:
        case = decode(msg["prompt"])
        p = case.parsed
        guesses = predict(p.facts, case.task, case.reversed_rules, p.lower, p.order)
        require(guesses["correct"] == key["expected"], "full procedure drift")
        if (case.task, key["state"], p.view, p.steps) == ("action", "group_all", "L5", False) and (
                key["variant"] in ("base", "meter_ids", "transfer")):
            rows = p.facts.assignments
            recovered = recover_ids(rows[0].meter, [(a.start, a.end) for a in rows])
            label = "ambiguous"
            if recovered is not None:
                label = "reconstructed" if recovered == tuple(a.meter for a in rows) else "incorrect"
            residual[key["variant"]][label] += 1
        predictions[msg["id"]] = guesses
        expected[msg["id"]] = key["expected"]
        if (case.task, key["variant"], p.view, p.steps) == ("action", "base", "L5", False):
            for name, guess in guesses.items():
                base[name][classify(key["expected"], {"response": guess})] += 1
    counts, sites = defaultdict(Counter), defaultdict(set)
    for link in links:
        kind, task = link["kind"], link["task"]
        if kind not in GUARDS:
            continue
        a, b = link["first"], link["second"]
        for method in methods(task, kind):
            group = task, kind, method, link["changes"], link["view"], link["guidance"]
            c = counts[group]
            sites[group].add(link["site"])
            c["factories"] = len(sites[group])
            x, y = predictions[a][method], predictions[b][method]
            c["pairs"] += 1
            c["both_correct"] += (x, y) == (expected[a], expected[b])
            c["same_prediction"] += x == y
            if task == "action":
                for i, guess in ((a, x), (b, y)):
                    c[classify(expected[i], {"response": guess})] += 1
    results = {}
    for task in ("action", "authority", "metric", "threshold"):
        for kind in GUARDS:
            for method in methods(task, kind):
                for changed in (True, False):
                    if kind == "start_duplicate":
                        if changed:
                            continue
                    elif not changed and task in ("authority", "metric"):
                        continue
                    label = ".".join((task, kind, method, "changed" if changed else "stable"))
                    groups = PLAN["guidance"] if task == "action" else ("goal",)
                    for view in VIEWS:
                        for guidance in groups:
                            c = counts[task, kind, method, changed, view, guidance]
                            enforce(task, kind, method, changed, c)
                            require(results.setdefault(label, c) == c, "representation-dependent diagnostic")
    for count in base.values():
        count["scheduled"] = sum(count.values())
        count["exact"] = sum(count[r] for r in CORRECT)
    return dict(purpose="deterministic falsification only", views_checked=VIEWS,
                action_guidance_checked=PLAN["guidance"], base_action_outcomes_one_view=base,
                per_view_per_guidance=results, assignment_ids_from_one_id_and_periods=residual)


def temporal_features(f):
    """Additional visible features for the exposed, leave-one-order-out cue screen."""
    changes = {a.meter: a.start for a in f.assignments if a.start > 1}
    return dict(report_day=f.report, n_m7=sum(r.meter == "M7" for r in f.runs),
                n_m7_production=sum(r.meter == "M7" and r.status == "production" for r in f.runs),
                on_boundary=any(r.day in changes.values() for r in f.runs),
                m7_earlier=changes["M7"] < changes["M8"],
                anchor_count=sum(latest(f.runs, m) == d for m, d in changes.items()),
                future_notices=sum(n.start > f.report for n in f.notices),
                starts_today=sum(n.start == f.report for n in f.notices))
