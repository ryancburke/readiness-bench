"""Model-visible text. The renderer never receives a site, answer or request ID."""

from itertools import product

from .reference import ALL, EXCLUDE, Run

LAYOUTS = ("coded", "descriptive")
CONDITIONS = tuple(product(LAYOUTS, (False, True), (False, True)))

GOAL = """Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?
The site either includes all runs or excludes changeovers. No other rules apply.
If the supplied evidence does not determine a unique winner, return INSUFFICIENT.
Return exactly one label from A, B, INSUFFICIENT."""

RULES = {
    ALL: "This site includes all runs.",
    EXCLUDE: "This site excludes changeovers.",
}
GUIDANCE = (
    "For each rule consistent with the evidence, filter the runs, sum energy and "
    "output separately for each line, divide the totals and compare the winners across rules."
)


def render(runs: tuple[Run, ...], layout: str, visible_rule: str | None, guided: bool) -> str:
    parts = [GOAL]
    if layout == "coded":
        parts.extend([
            "MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), "
            "MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)",
            "MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17",
        ])
        parts.extend(",".join(map(str, row)) for row in runs)
    elif layout == "descriptive":
        names = {"N": "normal", "C": "changeover"}
        parts.append("line,run type,output (kg),energy (kWh)")
        parts.extend(f"{line},{names[kind]},{kg},{kwh}" for line, kind, kg, kwh in runs)
    else:
        raise ValueError(f"unknown layout {layout!r}")
    if visible_rule is not None:
        parts.append(RULES[visible_rule])
    if guided:
        parts.append(GUIDANCE)
    return "\n".join(parts)
