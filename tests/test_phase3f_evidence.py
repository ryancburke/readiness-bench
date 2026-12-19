"""Independent visible-text arithmetic and counterbalance checks. No model is loaded."""

import json
import unittest
from collections import Counter
from decimal import Decimal
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.sites import ORDERS
from readiness_bench.phase3d.design import EXTRA, SITES
from readiness_bench.phase3f.design import CELLS, DUAL, KNOWN
from readiness_bench.phase3f.panel import public, verify_panel
from tests.test_phase3d_evidence import read as old_answer
from readiness_bench.phase3d.panel import build as old_build


def read(text):
    """Infer task from table fields, then derive the decision without importing the scorer."""
    lines = text.splitlines()
    rule = lines[-2].split()[-1].strip(".")
    order = "".join(v[0] for v in lines[-1].split("from ")[1].split(".")[0].split(", "))
    labels = lines[-5].split()
    records = [dict(zip(labels, row.split(), strict=True)) for row in lines[-4:-2]]
    if labels[0] == "column":
        [out] = [row["column"] for row in records if row["rule"] == rule]
        return out, records[0]["column"], order
    if "kg" in labels:
        a, b = records
        cross = int(a["kWh"]) * int(b["kg"]) - int(b["kWh"]) * int(a["kg"])
        if cross == 0:
            raise ValueError("unplanned tie")
        answer = (a if cross > 0 else b)["line"]
    else:
        cols = labels[1:] if len(labels) == 2 or rule == "UNKNOWN" else [rule]
        answers = set()
        for col in cols:
            rates = {row["line"]: Decimal(row[col]) for row in records}
            if rates["A"] == rates["B"]:
                raise ValueError("rounded tie")
            answers.add(max(rates, key=rates.get))
        answer = answers.pop() if len(answers) == 1 else "INSUFFICIENT"
    return answer, records[0]["line"], order


class ComponentInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)
        cls.keys = list(map(json.loads, (cls.root / "private/key.jsonl").read_bytes().splitlines()))
        cls.pairs = list(zip(public(cls.root), cls.keys, strict=True))
        cls.prompts = {(k["site"], k["task"], k["rule"], k["variant"]): p["prompt"] for p, k in cls.pairs}

    def test_from_text_alone(self):
        old = old_build()
        anchors = {}
        for msg, key in zip(map(json.loads, old["prompts.jsonl"].splitlines()),
                            map(json.loads, old["private/key.jsonl"].splitlines()), strict=True):
            if key["schema"] == "named" and key["compute"] == "rates":
                anchors[key["site"], key["rule"], key["variant"]] = old_answer(msg["prompt"])
        self.assertEqual(len(self.prompts), 864)
        self.assertEqual(len(set(self.prompts.values())), 864)
        for p, k in self.pairs:
            self.assertEqual(set(p), {"call", "cap", "prompt", "prompt_sha256"})
            self.assertEqual(p["cap"], 32)
            self.assertEqual(p["call"], k["call"])
            answer = read(p["prompt"])
            self.assertEqual(answer, (k["expected"], k["first"], k["order"]))
            if k["task"] != "route":
                self.assertEqual(answer, anchors[k["site"], k["rule"], k["variant"]])

    def test_balanced_options_and_labels(self):
        for task, rule in CELLS:
            cases = [k for k in self.keys if (k["task"], k["rule"], k["variant"]) == (task, rule, "base")]
            self.assertEqual(len(cases), 48)
            self.assertEqual(Counter(k["order"] for k in cases), dict.fromkeys(ORDERS, 8))
            if rule == "UNKNOWN":
                self.assertEqual(Counter(k["expected"] for k in cases), {"A": 12, "B": 12, "INSUFFICIENT": 24})
            else:
                cells = Counter((k["order"], k["expected"], k["first"]) for k in cases)
                self.assertEqual(cells, dict.fromkeys(product(ORDERS, "AB", "AB"), 2))
        for rule in KNOWN:
            guesses = []
            for i in SITES:
                text = self.prompts[i, "totals", rule, "base"]
                records = [r.split() for r in text.splitlines()[-4:-2]]
                guess = max(records, key=lambda x: int(x[2]))[0]
                guesses.append(guess == read(text)[0])
            self.assertEqual(sum(guesses), 24)

    def test_matched_wording_and_policy_switch(self):
        for (i, t, r, v), p in self.prompts.items():
            lines = p.splitlines()
            if t == "compact":
                other = self.prompts[i, "guided", r, v].splitlines()
                self.assertEqual([n for n, (a, b) in enumerate(zip(lines, other, strict=True)) if a != b], [4])
            if t in DUAL:
                other = self.prompts[i, t, "UNKNOWN", v].splitlines()
                self.assertEqual(lines[:-2] + lines[-1:], other[:-2] + other[-1:])
            if i in EXTRA and v == "base":
                entity = self.prompts[i, t, r, "entity"].splitlines()
                flipped = lines.copy()
                for n in (-4, -3):
                    flipped[n] = {"A": "B", "B": "A"}[lines[n][0]] + lines[n][1:]
                self.assertEqual(entity, flipped)
                evidence = self.prompts[i, t, r, "evidence"].splitlines()
                self.assertEqual(lines[:-4] + lines[-4:-2][::-1] + lines[-2:], evidence)
                options = self.prompts[i, t, r, "options"].splitlines()
                self.assertEqual(lines[:-1], options[:-1])
                self.assertEqual(lines[-1].translate(str.maketrans("AB", "BA")), options[-1])

    def test_public_and_private_drift(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "root"
            verify_panel(folder, create=True)
            with self.assertRaises(FileExistsError):
                verify_panel(folder, create=True)
            for name in ("private/key.jsonl", "prompts.jsonl"):
                with (folder / name).open("ab") as stream:
                    stream.write(b"\n")
                with self.assertRaises(ValueError):
                    verify_panel(folder)
                if name.startswith("private"):
                    self.assertEqual(len(public(folder)), 864)
            with self.assertRaises(ValueError):
                public(folder)
