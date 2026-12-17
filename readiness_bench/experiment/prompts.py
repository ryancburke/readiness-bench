"""Only visible records and instructions belong here. No reference or schedule access."""

from dataclasses import dataclass
from itertools import product

from ..prompts import GOAL, GUIDANCE, RULES
from ..reference import Run


@dataclass(frozen=True)
class Condition:
    layout: str = "coded"
    supplied: bool = True
    guided: bool = False
    numbers: bool = True
    status: bool = True
    change: str = ""
    task: str = "decision"


FACTORIAL = {
    "-".join((layout, "supplied" if policy else "hidden", "steps" if steps else "goal")):
    Condition(layout, policy, steps)
    for layout, policy, steps in product(("coded", "descriptive"), (False, True), (False, True))
}
CONDITIONS = {
    **FACTORIAL,
    "opaque": Condition(supplied=False, numbers=False, status=False),
    "units": Condition(supplied=False, status=False),
    "no-numbers": Condition(numbers=False),
    "conflict": Condition(supplied=False, change="conflict"),
    "no-status": Condition(status=False),
    **{change: Condition(change=change) for change in
       ("repeat-rule", "memo", "wh", "reverse", "swap-lines", "other-rule")},
    "field-keyed": Condition(task="field"),
    "field-missing": Condition(numbers=False, task="field"),
    "status-keyed": Condition(task="status"),
    "status-missing": Condition(status=False, task="status"),
}
QUESTIONS = {
    "decision": GOAL,
    "field": ("Which field records output in kg? If the evidence does not uniquely identify it, "
              "return INSUFFICIENT.\nReturn exactly one label from X17, X42, INSUFFICIENT."),
    "status": ("Which code denotes normal runs? If the evidence does not uniquely identify it, "
               "return INSUFFICIENT.\nReturn exactly one label from P, Q, INSUFFICIENT."),
}


def render(rows: tuple[Run, ...], c: Condition, output: str, normal: str, rule: str | None) -> str:
    """Rule is already redacted. Rows have already undergone any permutation."""
    if c.supplied != (rule is not None):
        raise ValueError("inconsistent policy visibility")
    lines = [QUESTIONS[c.task], "Each row is one run."]
    if c.layout == "descriptive":
        columns = "output (kg),energy (kWh)" if output == "X17" else "energy (kWh),output (kg)"
        lines.append("line,run type," + columns)
        for line, kind, kg, kwh in rows:
            status = "normal" if kind == "N" else "changeover"
            x, y = (kg, kwh) if output == "X17" else (kwh, kg)
            lines.append(f"{line},{status},{x},{y}")
    else:
        lines.append("LN_ID is the line.")
        change = "Q" if normal == "P" else "P"
        energy = "X42" if output == "X17" else "X17"
        unit = "Wh" if c.change == "wh" else "kWh"
        if c.status:
            lines.append(f"STS codes: {normal} = normal, {change} = changeover.")
        else:
            lines.append("STS codes P and Q denote normal and changeover in unknown order. "
                         "Both mappings are possible.")
        if c.numbers:
            lines.append(f"{output} = output (kg), {energy} = energy ({unit}).")
        else:
            lines.append("X17 and X42 denote output (kg) and energy (kWh) in unknown order. "
                         "Both mappings are possible.")
        if unit == "Wh":
            lines.append("1000 Wh = 1 kWh.")
        lines.append("LN_ID,STS,X17,X42")
        for line, kind, kg, kwh in rows:
            status = normal if kind == "N" else change
            value = kwh * (1000 if unit == "Wh" else 1)
            x, y = (kg, value) if output == "X17" else (value, kg)
            lines.append(f"{line},{status},{x},{y}")
    if c.change == "conflict":
        lines.append("Two equally authoritative notices disagree. One says to include all runs. "
                     "The other says to exclude changeovers. Exactly one applies. "
                     "There is no way to tell which.")
    elif rule:
        lines.append(RULES[rule])
        if c.change == "repeat-rule":
            lines.append(RULES[rule])
    if c.change == "memo":
        lines.append("Office notice: The archive room is painted blue. Visitor badges are available at reception.")
    if c.guided:
        lines.append(GUIDANCE)
    return "\n".join(lines)
