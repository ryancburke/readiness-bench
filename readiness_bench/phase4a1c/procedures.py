"""Falsification procedures. Only the single decoded public case is available here."""

from collections import Counter
from functools import lru_cache

from ..phase4a.domain import FLIP
from ..phase4a1.diagnostics import require
from ..phase4a1.v2.guards import answer, resolve, truth_if_joined
from ..phase4a1b.cases import OPPOSITE
from .config import STOP

METHODS = tuple(STOP["additional_methods"])


def alternating(f):
    """Hide both later destinations on a three-interval meter, keeping dates."""
    meters = Counter(a.meter for a in f.assignments)
    [m] = [meter for meter, count in meters.items() if count == 3]
    starts = sorted(a.start for a in f.assignments if a.meter == m)
    [first] = [a.line for a in f.assignments if a.meter == m and a.start == 1]
    result = []
    for r in f.runs:
        if r.meter == m:
            result.append(FLIP[first] if starts[1] <= r.day < starts[2] else first)
        else:
            [line] = [a.line for a in f.assignments if a.meter == r.meter and a.start <= r.day < a.end]
            result.append(line)
    return tuple(result)


def active(f, *, inactive=False, open_ended=False):
    """Apply the two incorrect policy assumptions independently or together."""
    local = [n for n in f.notices if n.scope == "P1"]
    now = [n for n in local if n.start <= f.report < n.end]
    if inactive and len(now) == 1:
        [old] = [n for n in local if not n.start <= f.report < n.end]
        return [("P1", OPPOSITE[old.rule])]
    if now:
        return [("P1", n.rule) for n in now]
    return [(n.scope, n.rule) for n in f.notices if n.scope == f.parent
            and n.start <= f.report and (open_ended or f.report < n.end)]


@lru_cache(maxsize=16384)
def results(f):
    correct, alternate = truth_if_joined(f), alternating(f)
    methods = {
        "alternate": (alternate, active(f)),
        "inactive": (correct, active(f, inactive=True)),
        "open_ended": (correct, active(f, open_ended=True)),
        "combined": (alternate, active(f, inactive=True, open_ended=True)),
    }
    require(tuple(methods) == METHODS, "wrong method list")
    return {name: resolve(f.runs, lines, f.parent, notices)
            for name, (lines, notices) in methods.items()}


def predict(case):
    p = case.parsed
    guesses = {name: answer(result, case.task, p.lower) for name, result in results(p.facts).items()}
    require(all(g not in ("UNRANKABLE", "UNRESOLVED") for g in guesses.values()), "undefined proxy")
    if case.task == "action":
        require(set(guesses.values()) <= {"A", "B", "INSUFFICIENT"}, "invalid action")
    return guesses
