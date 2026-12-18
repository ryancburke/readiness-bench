"""Independent arithmetic and presentation checks from public prompt text only."""

import json
import re
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.panel import create
from readiness_bench.calibration.panel import schedule as previous_calibration
from readiness_bench.label_swap.panel import schedule as previous_swaps


def read(text: str):
    """Parse tables or node records without using the generator, its parser or key."""
    tables = {3: [], 4: [], 5: []}
    for line in text.splitlines():
        if re.match(r"^\d+,", line):
            fields = line.split(",")
        elif re.match(r"^(Assignment|Run|Reading):\d+ ", line):
            tag, *parts = line.split()
            attributes = dict(v.split("=") for v in parts)
            kind, key = tag.split(":")
            roles = {
                "Assignment": ["meter_id", "line", "start_day", "end_day"],
                "Run": ["day", "status", "output_kg"],
                "Reading": ["meter_id", "energy_kWh"],
            }
            fields = [key] + [attributes[k] for k in roles[kind]]
        else:
            continue
        tables[len(fields)].append(fields)
    if [len(tables[k]) for k in (3, 4, 5)] != [6, 6, 4]:
        raise ValueError("unexpected record counts")
    possible = set()
    for include in (False, True):
        if include and "Exclude all changeovers." in text:
            continue
        if not include and "Include all changeovers." in text:
            continue
        energy, mass = Counter(), Counter()
        for rid, meter, kwh in tables[3]:
            [(day, status, kg)] = [(int(d), kind, q) for key, d, kind, q in tables[4] if rid == key]
            if not include and status in ("Q", "changeover"):
                continue
            [entity] = [letter for _, m, letter, lo, hi in tables[5]
                        if meter == m and day in range(int(lo), int(hi))]
            energy[entity] += int(kwh)
            mass[entity] += int(kg)
        a, b = [Decimal(energy[x]) / mass[x] for x in "AB"]
        if a == b:
            raise ValueError("unexpected tie")
        possible.add("A" if a > b else "B")
    answer = possible.pop() if len(possible) == 1 else "INSUFFICIENT"
    options = text.split("Return exactly one label from ")[1].split(".")[0]
    return answer, tables[5][0][2], "".join(x[0] for x in options.split(", "))


class EvidenceChecks(unittest.TestCase):
    def test_prompt_only_reconstruction_and_no_reuse(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "pilot"
            create(path)
            visible = list(map(json.loads, (path / "panel.jsonl").read_bytes().splitlines()))
            predictions = {r["call"]: read(r["prompt"]) for r in visible}
            previous = {r["prompt"] for r in previous_calibration() + previous_swaps()}
            self.assertFalse(previous.intersection(r["prompt"] for r in visible))
            self.assertEqual(len(predictions), 288)
            keys = list(map(json.loads, (path / "private/key.jsonl").read_bytes().splitlines()))
            for k in keys:
                self.assertEqual(predictions[k["call"]], (k["expected"], k["first"], k["order"]))
            # A hidden rule can have opposite effects on the same presented facts.
            reversals = [r for r in visible if predictions[r["call"]][0] == "INSUFFICIENT"]
            self.assertEqual(len(reversals), 24)
            for r in reversals:
                alternatives = {read(r["prompt"].replace("The local rule was not recorded.", clause))[0]
                                for clause in ("Include all changeovers.", "Exclude all changeovers.")}
                self.assertEqual(alternatives, {"A", "B"})
