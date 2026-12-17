"""Stateless, text-only controls. No generator, scorer, key or metadata imports."""

import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

if __name__ == "__main__":
    # Only the existing stand-alone visible parser is a local dependency.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "validity"))
    import shortcuts
else:
    from ..validity import shortcuts


def actions(text: str) -> dict[str, str]:
    evidence = shortcuts.parse_prompt(text)
    picks = shortcuts.predict(text)
    rows = evidence.rows
    normal = [r for r in rows if r.kind == "N"]
    for name, line in (("raw-first", rows[0]), ("raw-last", rows[-1]),
                       ("normal-first", normal[0]), ("normal-last", normal[-1])):
        picks[name] = line.line if evidence.rule else "INSUFFICIENT"
    for field, magnitude, extreme in (("kwh", "energy-digits", "maximum-energy"),
                                      ("kg", "production-digits", "minimum-production")):
        a, b = ([getattr(r, field) for r in rows if r.line == label] for label in "AB")
        for name, f in ((magnitude, lambda xs: sum(map(len, map(str, xs)))),
                        (extreme, max if field == "kwh" else min)):
            diff = (f(a) - f(b)) * (1 if field == "kwh" else -1)
            picks[name] = ("INSUFFICIENT" if evidence.rule is None or diff == 0
                           else "A" if diff > 0 else "B")
    return picks


def structured(text: str) -> dict:
    """Derive totals from the other contract independently, using CSV and fractions."""
    if 'Return only a JSON object with exactly two fields, "action" and "totals".' not in text:
        raise ValueError("wrong endpoint")
    lines = text.splitlines()
    headers = ("line,run type,output (kg),energy (kWh)", "MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17")
    positions = [i for i, line in enumerate(lines) if line in headers]
    if len(positions) != 1:
        raise ValueError("expected one table")
    index = positions[0]
    normal, change = ("normal", "changeover") if lines[index] == headers[0] else ("N", "C")
    body = lines[index + 1:]
    if body and body[-1].startswith("For each rule consistent with the evidence,"):
        body.pop()
    rules = ("all", "exclude")
    if body and body[-1] == "This site includes all runs.":
        rules = ("all",)
        body.pop()
    elif body and body[-1] == "This site excludes changeovers.":
        rules = ("exclude",)
        body.pop()
    totals = {rule: {label: {"kg": 0, "kwh": 0} for label in "AB"} for rule in rules}
    seen = set()
    for label, kind, output, energy in csv.reader(body, strict=True):
        if label not in ("A", "B") or kind not in (normal, change):
            raise ValueError("unknown label or run type")
        if not all(s.isascii() and s.isdecimal() and int(s) > 0 for s in (output, energy)):
            raise ValueError("bad measurement")
        seen.add((label, kind))
        for rule in rules:
            if rule == "all" or kind == normal:
                totals[rule][label]["kg"] += int(output)
                totals[rule][label]["kwh"] += int(energy)
    if len(seen) != 4:
        raise ValueError("incomplete records")
    winners = set()
    for values in totals.values():
        a, b = (Fraction(values[line]["kwh"], values[line]["kg"]) for line in "AB")
        if a == b:
            raise ValueError("tied official comparison")
        winners.add("A" if a > b else "B")
    return {"action": winners.pop() if len(winners) == 1 else "INSUFFICIENT", "totals": totals}


if __name__ == "__main__":
    for raw in sys.stdin:
        prompt = json.loads(raw)
        if not isinstance(prompt, str):
            raise ValueError("only one prompt string is allowed")
        result = structured(prompt) if '"totals"' in prompt else actions(prompt)
        print(json.dumps(result, sort_keys=True))
