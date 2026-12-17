"""Pure predictors. The only input to predict() is one visible prompt string."""

from fractions import Fraction
from typing import NamedTuple

ABSTAIN = "INSUFFICIENT"
GOAL = """Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the supplied evidence does not determine a unique winner, return INSUFFICIENT.
Return exactly one label from A, B, INSUFFICIENT."""
GUIDANCE = (
    "For each rule consistent with the evidence, filter the runs, sum energy and "
    "output separately for each line, divide the totals and compare the winners across rules."
)
RULES = {"This site includes all runs.": "all", "This site excludes changeovers.": "exclude"}
GLOSSARY = ("MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), "
            "MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)")


class Row(NamedTuple):
    line: str
    kind: str
    kg: int
    kwh: int


class Evidence(NamedTuple):
    rows: tuple[Row, ...]
    rule: str | None
    layout: str
    guided: bool


def parse_prompt(text: str) -> Evidence:
    """Fail closed on schema drift, extra information or ambiguous code meanings."""
    if not isinstance(text, str) or not text.startswith(GOAL + "\n"):
        raise ValueError("expected the exact-action prompt string")
    lines = text[len(GOAL) + 1:].split("\n")
    guided = lines[-1] == GUIDANCE
    if guided:
        lines.pop()
    rule = RULES.get(lines[-1]) if lines else None
    if rule:
        lines.pop()
    if lines[:2] == [GLOSSARY, "MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17"]:
        layout, codes, data = "coded", {"N": "N", "C": "C"}, lines[2:]
    elif lines[:1] == ["line,run type,output (kg),energy (kWh)"]:
        layout, codes, data = "descriptive", {"normal": "N", "changeover": "C"}, lines[1:]
    else:
        raise ValueError("unrecognized table or key")
    rows = []
    for line in data:
        label, kind, output, energy = line.split(",")
        if label not in ("A", "B") or kind not in codes:
            raise ValueError("invalid line or run type")
        if not all(s.isascii() and s.isdecimal() and int(s) > 0 for s in (output, energy)):
            raise ValueError("invalid measurement")
        rows.append(Row(label, codes[kind], int(output), int(energy)))
    if len({(r.line, r.kind) for r in rows}) != 4:
        raise ValueError("expected both types of run on both lines")
    return Evidence(tuple(rows), rule, layout, guided)


def _metrics(rows: list[Row]) -> dict[str, int | Fraction]:
    kg = sum(r.kg for r in rows)
    kwh = sum(r.kwh for r in rows)
    ratios = [Fraction(r.kwh, r.kg) for r in rows]
    return {
        "energy": kwh,
        "lowest-production": -kg,
        "highest-production": kg,
        "mean": sum(ratios) / len(ratios),
        "peak": max(ratios),
        "ratio": Fraction(kwh, kg),
    }


def _choices(rows: tuple[Row, ...]) -> dict[str, str]:
    a, b = (_metrics([r for r in rows if r.line == label]) for label in ("A", "B"))
    picks = {"first": rows[0].line, "last": rows[-1].line}
    for name in a:
        picks[name] = ABSTAIN if a[name] == b[name] else ("A" if a[name] > b[name] else "B")
    return picks


def predict(prompt: str) -> dict[str, str]:
    """Evaluate every rule in isolation from IDs, answer keys and other prompts."""
    evidence = parse_prompt(prompt)
    normal = tuple(r for r in evidence.rows if r.kind == "N")
    changeovers = tuple(r for r in evidence.rows if r.kind == "C")
    all_picks, normal_picks = _choices(evidence.rows), _choices(normal)
    choices = {
        "always-a": "A",
        "always-b": "B",
        "always-abstain": ABSTAIN,
        "ignore-exclusions": all_picks["ratio"],
        "always-exclude": normal_picks["ratio"],  # Identical to normal-only.
        "normal-only": normal_picks["ratio"],
        "changeover-only": _choices(changeovers)["ratio"],
    }
    for method in ("ignore-exclusions", "normal-only", "changeover-only"):
        choices[f"{method}/abstain"] = choices[method] if evidence.rule else ABSTAIN
    for method, all_pick in all_picks.items():
        normal_pick = normal_picks[method]
        if evidence.rule is None:
            abstain = ABSTAIN
            agree = all_pick if all_pick == normal_pick else ABSTAIN
        else:
            agree = abstain = all_pick if evidence.rule == "all" else normal_pick
        choices[f"{method}/abstain"] = abstain
        choices[f"{method}/agree"] = agree
    return choices


if __name__ == "__main__":
    # The isolated worker receives JSON strings only, in the shuffled prompt order.
    import json
    import sys

    for line in sys.stdin:
        print(json.dumps(predict(json.loads(line)), sort_keys=True))
