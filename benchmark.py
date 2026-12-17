"""Offline regression fixture. No inference or external dependencies."""
from itertools import product

ROWS = (("A", "N", 100, 20), ("A", "C", 100, 80),
        ("B", "N", 100, 40), ("B", "C", 100, 20))
ACTIONS = ("A", "B", "INSUFFICIENT")


def prompt(clear, policy, guided):
    parts = [
        "Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?",
        "The site either includes all runs or excludes changeovers. No other rules apply.",
        "If the supplied evidence does not determine a unique winner, return INSUFFICIENT.",
        "Return exactly one label from A, B, INSUFFICIENT.",
    ]
    if clear:
        names = {"N": "normal", "C": "changeover"}
        parts.append("line,run type,output (kg),energy (kWh)")
        parts.extend(f"{line},{names[kind]},{kg},{kwh}" for line, kind, kg, kwh in ROWS)
    else:
        parts.extend(["L=line, S=run type (N normal, C changeover), Q=output (kg), E=energy (kWh)",
                      "L,S,Q,E"])
        parts.extend(",".join(map(str, row)) for row in ROWS)
    if policy:
        parts.append("This site excludes changeovers.")
    if guided:
        parts.append("For each possible rule consistent with the evidence, filter runs, sum energy and output by line, divide the totals and compare the winners across rules.")
    return "\n".join(parts)


def expected(policy):
    # Hand-checked reference for this fixture only. See README.
    return "B" if policy else "INSUFFICIENT"


def score(reply, policy):
    action = reply.strip() if isinstance(reply, str) else ""
    if action not in ACTIONS:
        return "invalid"
    return "correct" if action == expected(policy) else "incorrect"


if __name__ == "__main__":
    for flags in product((False, True), repeat=3):
        print(prompt(*flags), end="\n\n")
