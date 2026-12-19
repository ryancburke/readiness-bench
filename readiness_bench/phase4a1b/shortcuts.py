"""Documented faulty procedures. Predictions take public records only, never trial metadata."""

from collections import Counter
from functools import lru_cache
from itertools import permutations

from ..phase4a.domain import ABSTAIN, FLIP
from ..phase4a.diagnostics import proxies
from ..phase4a1.diagnostics import strategies
from ..phase4a1.generate import physical
from ..phase4a1.reference import Result
from ..phase4a1.v2.guards import answer, latest, resolve, truth_if_joined
from .cases import OPPOSITE


def partial_roster(runs, first, starts):
    """First row and start dates only. Exact review method when there are two meters.

    With extra meters, assign remaining change dates cyclically in meter order,
    assuming an opposite initial line and a switch every time.
    """
    dates = sorted(d for d in (first.start, *starts) if d > 1)
    meters = sorted({r.meter for r in runs} - {first.meter})
    threshold = first.end if first.start == 1 else first.start
    initial = first.line if first.start == 1 else FLIP[first.line]
    if threshold in dates:
        dates.remove(threshold)
    thresholds = {m: dates[i::len(meters)] for i, m in enumerate(meters)}
    thresholds[first.meter] = [threshold]
    return tuple(initial if (r.meter == first.meter) != (sum(r.day >= d for d in thresholds[r.meter]) % 2)
                 else FLIP[initial] for r in runs)


def policy_signature(f):
    current = [n for n in f.notices if n.start <= f.report < n.end]
    counts = Counter(n.scope for n in current)
    plant, parent = counts["P1"], counts[f.parent]
    first = next((n.rule for n in current if n.scope == f.parent), None)
    return plant, parent, len(current)-plant-parent, first


def count_policy(plant, parent, other, label):
    """The review shortcut. A sole local notice without a parent was absent in v2.
    When its assumed parent is unavailable, the extension reports missing policy.
    """
    if plant >= 2:
        return "PLANT_CONFLICT"
    if not parent:
        return "MISSING"
    if plant:
        return "PLANT_"+OPPOSITE[label]
    if parent > 1 and other != 2:
        return "GROUP_CONFLICT"
    return "GROUP_"+label


def using(runs, lines, authority):
    ws = physical(lines, runs)
    admitted = tuple(w for w in ws if authority.endswith("_"+w.rule))
    return Result(authority, admitted or ws)


def reduced(f):
    lines = partial_roster(f.runs, f.assignments[0], tuple(a.start for a in f.assignments[1:]))
    return using(f.runs, lines, count_policy(*policy_signature(f)))


@lru_cache(maxsize=2048)
def calendar(runs, unlabelled, reverse):
    """Match unlabelled histories to last production days without looking at roster IDs.
    Shared endpoints are spliced in public order, then date matches are maximized.
    """
    chains = [[a] for a in unlabelled if a[1] == 1]
    for row in sorted((a for a in unlabelled if a[1] > 1), key=lambda a: a[1]):
        next(chain for chain in chains if chain[-1][2] == row[1]).append(row)
    meters = sorted({r.meter for r in runs})
    last = {m: latest(runs, m) for m in meters}
    changes = [{s for _, s, _ in chain[1:]} for chain in chains]
    options = permutations(sorted(range(len(chains)), reverse=reverse))
    best = max(options, key=lambda ids: sum(last[m] in changes[i] for m, i in zip(meters, ids, strict=True)))
    paths = dict(zip(meters, best, strict=True))
    return tuple(next(line for line, s, e in chains[paths[r.meter]] if s <= r.day < e) for r in runs)


def toggle(f):
    """Give the method all meter IDs and dates, but only each meter's first line."""
    result = []
    for r in f.runs:
        first = next(a.line for a in f.assignments if a.meter == r.meter and a.start == 1)
        flips = sum(a.meter == r.meter and 1 < a.start <= r.day for a in f.assignments)
        result.append(FLIP[first] if flips % 2 else first)
    return tuple(result)


@lru_cache(maxsize=16384)
def predict(f, reverse, lower, order):
    """Each action is a legal reply. Faulty ties or empty denominators request review."""
    lines = truth_if_joined(f)
    current = [(n.scope, n.rule) for n in f.notices if n.start <= f.report < n.end]
    end_only = [(n.scope, n.rule) for n in f.notices if f.report < n.end]
    reference = resolve(f.runs, lines, f.parent, current)
    guesses = strategies(f, reverse, lower)
    guesses.update(always_A="A", always_B="B", always_defer=ABSTAIN,
                   first_option=ABSTAIN if order[0] == "I" else order[0])
    if len(reference.worlds) == 1:
        for name, line in proxies(f, reference.worlds[0]).items():
            guesses["proxy_"+name] = FLIP[line] if lower else line

    def decide(allocation, active):
        return answer(resolve(f.runs, allocation, f.parent, active), "action", lower)

    periods = tuple((a.line, a.start, a.end) for a in f.assignments)
    inferred = calendar(f.runs, periods, False)
    first = f.assignments[0]
    last = {m: latest(f.runs, m) or 21 for m in f.meters}
    one = tuple(first.line if ((r.meter == first.meter) == (r.day < last[r.meter])) == (first.start == 1)
                else FLIP[first.line] for r in f.runs)
    for name, active in (
        ("start_only", [(n.scope, n.rule) for n in f.notices if n.start <= f.report]),
        ("inclusive_end", [(n.scope, n.rule) for n in f.notices if n.start <= f.report <= n.end]),
        ("exclusive_start", [(n.scope, n.rule) for n in f.notices if n.start < f.report < n.end]),
        ("fixed_day_20", [(n.scope, n.rule) for n in f.notices if n.start <= 20 < n.end]),
        ("end_only", end_only),
    ):
        guesses[name] = decide(lines, active)
    coarse = partial_roster(f.runs, first, tuple(a.start for a in f.assignments[1:]))
    policy = count_policy(*policy_signature(f))
    guesses.update(calendar=decide(inferred, current),
                   calendar_reverse_ties=decide(calendar(f.runs, periods, True), current),
                   calendar_end_only=decide(inferred, end_only), one_row_last=decide(one, end_only),
                   partial_roster=decide(coarse, current), always_switch=decide(toggle(f), current),
                   count_policy=answer(using(f.runs, lines, policy), "action", lower),
                   reduced=answer(using(f.runs, coarse, policy), "action", lower))
    return {name: ABSTAIN if guess in ("TIE", "UNDEFINED", "UNRANKABLE") else guess
            for name, guess in guesses.items()}
