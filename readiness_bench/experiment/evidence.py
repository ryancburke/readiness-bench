"""An independent reader for the finite prompt grammar. No access to the site or design."""

import csv
import re
from fractions import Fraction
from itertools import product


def _consensus(values: set[str]) -> str:
    return next(iter(values)) if len(values) == 1 else "INSUFFICIENT"


def _metadata(lines: list[str]) -> tuple[list[str], list[str], int]:
    if len(lines) not in (3, 4) or lines[0] != "LN_ID is the line.":
        raise ValueError("unrecognised grain or metadata")
    status = re.fullmatch(r"STS codes: ([PQ]) = normal, ([PQ]) = changeover\.", lines[1])
    if status and status[1] != status[2]:
        normal = [status[1]]
    elif lines[1] == ("STS codes P and Q denote normal and changeover in unknown order. "
                      "Both mappings are possible."):
        normal = ["P", "Q"]
    else:
        raise ValueError("invalid run types")
    fields = re.fullmatch(r"(X17|X42) = output \(kg\), (X17|X42) = energy \((k?Wh)\)\.", lines[2])
    if fields and fields[1] != fields[2]:
        output = [fields[1]]
        scale = 1000 if fields[3] == "Wh" else 1
    elif lines[2] == ("X17 and X42 denote output (kg) and energy (kWh) in unknown order. "
                      "Both mappings are possible."):
        output, scale = ["X17", "X42"], 1
    else:
        raise ValueError("invalid measurement mapping")
    if lines[3:] != (["1000 Wh = 1 kWh."] if scale == 1000 else []):
        raise ValueError("unexplained conversion")
    return output, normal, scale


def _interpret(rows: list, output: str, normal: str, rule: str, scale: int, second: bool) -> dict:
    """Canonical facts and a rational comparison, calculated directly from visible cells."""
    decoded = []
    for line, code, x, y in rows:
        kg, energy = (y, x) if second else (x, y)
        if energy % scale:
            raise ValueError("expected lossless conversion")
        decoded.append((line, "N" if code == normal else "C", kg, energy // scale))
    totals = []
    for label in "AB":
        selected = [(kg, kwh) for line, status, kg, kwh in decoded
                    if label == line and (rule == "all" or status == "N")]
        totals.extend([sum(q for q, _ in selected), sum(e for _, e in selected)])
    qa, ea, qb, eb = totals
    if min(totals) <= 0 or Fraction(ea, qa) == Fraction(eb, qb):
        raise ValueError("empty group or tie outside this design")
    return {"rule": rule, "output": output, "normal": normal, "rows": decoded,
            "totals": totals, "winner": "A" if Fraction(ea, qa) > Fraction(eb, qb) else "B"}


def read(prompt: str) -> dict:
    lines = prompt.splitlines()
    if lines[0].startswith("Which line"):
        task = "decision"
        if lines[:4] != [
            "Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?",
            "The site either includes all runs or excludes changeovers. No other rules apply.",
            "If the supplied evidence does not determine a unique winner, return INSUFFICIENT.",
            "Return exactly one label from A, B, INSUFFICIENT.",
        ]:
            raise ValueError("unknown decision contract")
        start = 4
    else:
        suffix = " If the evidence does not uniquely identify it, return INSUFFICIENT."
        if lines[0] == "Which field records output in kg?" + suffix:
            task, options = "field", "X17, X42"
        elif lines[0] == "Which code denotes normal runs?" + suffix:
            task, options = "status", "P, Q"
        else:
            raise ValueError("unknown question")
        if lines[1] != f"Return exactly one label from {options}, INSUFFICIENT.":
            raise ValueError("unknown probe contract")
        start = 2
    if lines[start] != "Each row is one run.":
        raise ValueError("unspecified grain")
    start += 1
    coded = lines[start] not in ("line,run type,output (kg),energy (kWh)",
                                 "line,run type,energy (kWh),output (kg)")
    header = lines.index("LN_ID,STS,X17,X42") if coded else start
    if coded:
        outputs, normals, scale = _metadata(lines[start:header])
    else:
        outputs, normals, scale = ["output (kg)"], ["normal"], 1
    codes = ("P", "Q") if coded else ("normal", "changeover")
    rows = []
    for line, code, x, y in csv.reader(lines[header+1:header+9]):
        if line not in ("A", "B") or code not in codes or min(int(x), int(y)) <= 0:
            raise ValueError("invalid observation")
        rows.append((line, code, int(x), int(y)))
    if len(rows) != 8:
        raise ValueError("invalid row count")
    claims, steps, memo = [], False, False
    for statement in lines[header+9:]:
        if statement == "This site includes all runs.":
            claims.append("all")
        elif statement == "This site excludes changeovers.":
            claims.append("exclude")
        elif statement == ("Two equally authoritative notices disagree. One says to include all runs. "
                           "The other says to exclude changeovers. Exactly one applies. "
                           "There is no way to tell which."):
            claims.extend(["all", "exclude"])
        elif statement == ("For each rule consistent with the evidence, filter the runs, sum energy and "
                           "output separately for each line, divide the totals and compare the winners across rules."):
            steps = True
        elif statement == ("Office notice: The archive room is painted blue. "
                           "Visitor badges are available at reception."):
            memo = True
        else:
            raise ValueError("unknown additional evidence")
    policies = sorted(set(claims)) or ["all", "exclude"]
    second_field = lines[header].split(",")[-1]
    worlds = [_interpret(rows, x, n, p, scale, x == second_field)
              for x, n, p in product(outputs, normals, policies)]
    choices = {"decision": {w["winner"] for w in worlds}, "status": set(normals), "field": set(outputs)}
    return {
        "task": task, "columns": lines[header].split(","), "observations": rows,
        "grain": "one run", "energy_units_per_kwh": scale, "kg_field_options": outputs,
        "normal_code_options": normals, "policy_claims": claims, "policies": policies,
        "metric": "eligible sum(kWh) / sum(kg)" if task == "decision" else None,
        "steps": steps, "irrelevant_memo": memo, "worlds": worlds,
        "identified": {key: _consensus(values) for key, values in choices.items()},
    }
