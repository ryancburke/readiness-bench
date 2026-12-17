"""Optional totals-v1 contract prototype. Never used in the exact-action run."""

import json
from dataclasses import dataclass

from ..reference import ABSTAIN, ACTIONS, LINES, POLICIES, Site, expected_action, verified_reference
from ..responses import _reject_constant, _unique_object
from ..scoring import classify
from .shortcuts import parse_prompt

CONTRACT = """If the evidence does not determine a unique winner, set action to INSUFFICIENT.
Return only a JSON object with exactly two fields, "action" and "totals".
Use a string action of A, B or INSUFFICIENT.
In totals use "all" for all runs and "exclude" for normal runs only.
Include exactly the stated rule if known, otherwise include both rules.
Under each included rule give "A" and "B", each containing two positive integer
fields, "kg" and "kwh", with that line's eligible totals. Give no explanation."""


def totals_prompt(exact_prompt: str) -> str:
    """Replace the answer instruction on a copy of an existing visible prompt."""
    parse_prompt(exact_prompt)
    lines = exact_prompt.splitlines()
    return "\n".join([*lines[:2], CONTRACT, *lines[4:]])


@dataclass(frozen=True)
class Assessment:
    action_outcome: str
    totals_correct: bool | None
    consistent_with_totals: bool | None
    error: str | None = None


def _object(value: object, fields: tuple[str, ...]) -> dict:
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError(f"expected exactly {fields}")
    return value


def _parse(raw: str, rules: tuple[str, ...]) -> tuple[str, dict[str, tuple[int, ...]]]:
    if not isinstance(raw, str):
        raise ValueError("expected JSON text")
    obj = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    _object(obj, ("action", "totals"))
    if obj["action"] not in ACTIONS:
        raise ValueError("invalid action")
    totals = _object(obj["totals"], rules)
    values = {}
    for rule in rules:
        lines = _object(totals[rule], LINES)
        numbers = []
        for label in LINES:
            row = _object(lines[label], ("kg", "kwh"))
            for n in (row["kg"], row["kwh"]):
                if type(n) is not int or n <= 0:
                    raise ValueError("totals must be positive integers")
                numbers.append(n)
        values[rule] = tuple(numbers)
    return obj["action"], values


def assess(raw: str, site: Site, supplied: bool) -> Assessment:
    """Scorer side only. Judge the choice against evidence, never against claimed totals."""
    rules = (site.policy,) if supplied else POLICIES
    try:
        action, claimed = _parse(raw, rules)
    except ValueError as exc:
        return Assessment("invalid", None, None, str(exc))

    truth = verified_reference(site)
    expected = expected_action(truth, site.policy if supplied else None)
    correct = all(claimed[rule] == truth[rule][:4] for rule in rules)
    implied = set()
    for a_kg, a_kwh, b_kg, b_kwh in claimed.values():
        delta = a_kwh * b_kg - b_kwh * a_kg
        implied.add("A" if delta > 0 else "B" if delta < 0 else None)
    consistent = None
    if None not in implied:
        consistent = action == (ABSTAIN if len(implied) > 1 else implied.pop())
    return Assessment(classify(expected, {"response": action}), correct, consistent)
