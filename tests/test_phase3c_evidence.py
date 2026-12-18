"""Independent, public-text-only oracle. It never uses the assigned target."""

import json
import re
import unittest
from collections import Counter
from decimal import Decimal
from itertools import product

from readiness_bench.comparison.panel import build as previous
from readiness_bench.phase3c.design import EXTRA, TASKS
from readiness_bench.phase3c.panel import PUBLIC, build, fingerprints, pin
from tests.test_comparison_evidence import read as read_full


def read(text: str):
    if "total eligible kWh" in text:
        return read_full(text)
    lines = text.splitlines()
    order = "".join(v[0] for v in lines[-1].split("from ")[1].split(".")[0].split(", "))
    body = lines[1:-2]
    question = lines[0]
    if "production line" in question:
        key, day = re.findall(r"\d+", question)
        meter = dict(r.split(",") for r in body[1:3])[key]
        records = [r.split(",") for r in body[5:]]
        [answer] = [row[1] for row in records if row[0] == meter and
                    (len(row) == 2 or int(day) in range(int(row[2]), int(row[3])))]
        return answer, records[0][1], order

    if "official" in question:
        rule = body[-1].removeprefix("The local rule is ").rstrip(".")
        fields = body[1].split(",")[1:]
        values = {}
        for record in body[2:-1]:
            name, *numbers = record.split(",")
            values[name] = dict(zip(fields, map(Decimal, numbers), strict=True))
        possibilities = set()
        for field in fields if "not recorded" in rule else [rule]:
            a, b = [values[k][field] for k in "AB"]
            if a == b:
                raise ValueError("tie")
            possibilities.add("A" if a > b else "B")
        answer = possibilities.pop() if len(possibilities) == 1 else "INSUFFICIENT"
        return answer, next(iter(values)), order

    if "actual" in question:
        mapping = {}
        if body[0].startswith("Key: "):
            mapping = dict(entry.split("=") for entry in body.pop(0)[5:-1].split(", "))
        cols = [mapping.get(k, k) for k in body[0].split(",")]
        values = {r.split(",")[0]: Decimal(r.split(",")[cols.index("actual")]) for r in body[1:]}
    else:
        kg, kwh = Counter(), Counter()
        for line in body[2:]:
            label, quantity, energy = line.split(",")
            kg[label] += int(quantity)
            kwh[label] += int(energy)
        values = {l: Decimal(kwh[l]) / (kg[l] if "intensity" in question else 1) for l in kwh}
    if values["A"] == values["B"]:
        raise ValueError("tie")
    return max(values, key=values.get), next(iter(values)), order


class PromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = build()
        if fingerprints(files) != pin()["panel"]:
            raise ValueError("panel drift")
        cls.texts = list(map(json.loads, files[PUBLIC].splitlines()))
        cls.keys = list(map(json.loads, files["private/key.jsonl"].splitlines()))

    def test_from_text_alone(self):
        older = previous()
        seen = {p["prompt"] for f in ("panel.jsonl", "interface.jsonl")
                for p in map(json.loads, older[f].splitlines())}
        self.assertEqual(len(self.texts), 576)
        for k, p in zip(self.keys, self.texts, strict=True):
            self.assertEqual(k["call"], p["call"])
            self.assertNotIn(p["prompt"], seen)
            self.assertEqual(set(p), {"prompt", "call", "prompt_sha256", "cap"})
            self.assertEqual(read(p["prompt"]), (k["expected"], k["first"], k["order"]))

    def test_design_and_shortcuts(self):
        base = [k for k in self.keys if k["variant"] == "base"]
        for task in TASKS:
            rows = [k for k in base if k["task"] == task]
            self.assertEqual(len(rows), 24)
            self.assertEqual(sum(r["site"] in EXTRA for r in rows), 8)
            self.assertEqual(Counter(k["first"] for k in rows), {"A": 12, "B": 12})
            if task == "missing":
                self.assertEqual(Counter(k["expected"] for k in rows), {"A": 6, "B": 6, "INSUFFICIENT": 12})
                self.assertEqual(len({(k["order"], k["stratum"], k["first"]) for k in rows}), 24)
                continue
            self.assertEqual({(k["order"], k["first"], k["expected"]) for k in rows},
                             set(product(("ABI", "AIB", "IAB", "BAI", "BIA", "IBA"), "AB", "AB")))
            self.assertEqual(Counter(k["expected"] for k in rows if k["site"] in EXTRA), {"A": 4, "B": 4})
        by_cell = {(k["site"], k["task"], k["variant"]): p["prompt"]
                   for k, p in zip(self.keys, self.texts, strict=True)}
        energy, peak, cuts, latest, target = 0, 0, 0, 0, 0
        for i in range(1, 25):
            def get(t, v="base"):
                return by_cell[i, t, v]
            energy += read(get("sum"))[0] == read(get("grouped"))[0]
            rows = [r.split(",") for r in get("sum").splitlines()[3:-2]]
            peak += max(rows, key=lambda x: int(x[2]))[0] == read(get("sum"))[0]
            query = get("dated").splitlines()
            day = int(re.findall(r"\d+", query[0])[1])
            cut = int(query[6].split(",")[-1])
            cuts += day == cut
            latest += day >= cut
            named = get("named").splitlines()
            col = named[1].split(",").index("target")
            targets = {r.split(",")[0]: Decimal(r.split(",")[col]) for r in named[2:4]}
            target += max(targets, key=targets.get) == read(get("rate"))[0]
            self.assertEqual(get("policy").splitlines()[:-3], get("missing").splitlines()[:-3])
            if i in EXTRA:
                for t in TASKS:
                    self.assertEqual(get(t).rsplit("\n", 1)[0], get(t, "options").rsplit("\n", 1)[0])
                    self.assertEqual(read(get(t))[0], read(get(t, "evidence"))[0])
                    self.assertEqual(read(get(t))[0], read(get(t, "options"))[0])
                    self.assertEqual(read(get(t, "entity"))[0],
                                     {"A": "B", "B": "A", "INSUFFICIENT": "INSUFFICIENT"}[read(get(t))[0]])
        self.assertEqual((energy, peak, cuts, latest, target), (12, 12, 6, 12, 12))
