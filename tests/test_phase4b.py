"""Offline panel verification, synthetic runner checks and boundary tests."""

import io
import json
import re
import shutil
import unittest
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.experiment.pilot import sha
from readiness_bench.phase3g.panel import source
from readiness_bench.phase4b.analysis import compare, observations, score
from readiness_bench.phase4b.archive import audit, record
from readiness_bench.phase4b.dispatch import LOCAL, MOCK, check, replay, run, validate
from readiness_bench.phase4b.panel import MODELS, PRIVATE, PUBLIC, pin, public, verify_panel
from tests.test_comparison import Fake


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.root, cls.inputs = cls.folder / "pilot", cls.folder / "inputs"
        cls.inputs.mkdir()
        verify_panel(cls.root, create=True)
        shutil.copy(cls.root / PUBLIC, cls.inputs)
        cls.calls = public(cls.inputs)
        cls.keys = list(map(json.loads, (cls.root / PRIVATE).read_bytes().splitlines()))
        cls.ledger, cls.engine = cls.folder / "fake", Fake()
        with redirect_stdout(io.StringIO()):
            run(cls.inputs, "4b", cls.ledger, cls.engine, {}, 96)
        cls.manifest, cls.rows, _ = replay(cls.inputs, "4b", cls.ledger)

    def test_parent_and_disjoint_rates(self):
        docs = Path(__file__).resolve().parents[1] / "docs/phase4a4-evidence"
        for name, digest in pin()["phase4a4"].items():
            self.assertEqual(sha((docs / name).read_bytes()), digest)
        old = {row.split()[1] for p, _ in source() for row in p["prompt"].splitlines()[-4:-2]}
        new = {v for c in self.calls for v in re.findall(r"0\.\d{3}", c["prompt"])}
        self.assertEqual(len(new), 16)
        self.assertFalse(old & new)

    def test_independent_visible_reference_and_masked_twins(self):
        seen, twins, blocks = Counter(), defaultdict(list), defaultdict(set)
        for p, k in zip(self.calls, self.keys, strict=True):
            self.assertEqual(set(p), {"call", "prompt", "prompt_sha256", "cap"})
            self.assertEqual(p["call"], k["call"])
            self.assertEqual(sha(p["prompt"].encode()), p["prompt_sha256"])
            text = p["prompt"]
            lines = text.splitlines()
            rates = {l: Fraction(n) for l, n in re.findall(r"^([AB]) (0\.\d{3})$", text, re.M)}
            self.assertEqual(set(rates), {"A", "B"})
            self.assertNotEqual(*rates.values())
            high = " higher " in lines[0]
            self.assertEqual(high, " lower " not in lines[0])
            self.assertEqual(k["direction"], "higher" if high else "lower")
            self.assertEqual(k["first"], next(iter(rates)))
            expected = sorted(rates, key=rates.get)[int(high)]
            self.assertEqual(k["expected"], expected)
            self.assertEqual(k["gap"], abs(rates["A"] - rates["B"]) * 1000)
            order = "".join(s[0] for s in lines[-1].split("from ")[1].split(".")[0].split(", "))
            self.assertEqual(k["order"], order)
            self.assertCountEqual(order, "ABI")
            mode = k["mode"]
            if mode == "plain":
                self.assertNotRegex(text, "rule|changeover|NORMAL|ALL")
            else:
                cue = lines[-2].split()[-1].rstrip(".")
                self.assertEqual(cue, k["rule" if mode == "named" else "alias"])
                definition = lines[1].split(". ")
                self.assertEqual(cue, definition[int(k["rule"] == "NORMAL")].split()[0])
            seen[k["table"], mode, k["direction"], k["first"]] += 1
            twins[re.sub(r"0\.\d{3}", "?", text)].append(expected)
            blocks[k["table"]].add((tuple(sorted(rates.items())), order, k["rule"], k["alias"]))
        self.assertEqual(seen, dict.fromkeys(product(range(1, 9), ("plain", "named", "alias"),
                                                     ("higher", "lower"), "AB"), 1))
        self.assertEqual(len(twins), 48)
        self.assertTrue(all(sorted(t) == ["A", "B"] for t in twins.values()))
        self.assertTrue(all(len(v) == 1 for v in blocks.values()))

    def test_balance(self):
        for mode, direction, first in product(("plain", "named", "alias"), ("higher", "lower"), "AB"):
            group = [k for k in self.keys if (k["mode"], k["direction"], k["first"]) == (mode, direction, first)]
            self.assertEqual(Counter((k["expected"], k["rule"], k["gap"]) for k in group),
                             dict.fromkeys(product("AB", ("ALL", "NORMAL"), (7, 315)), 1))
            self.assertEqual(Counter((k["expected"], k["alias"]) for k in group),
                             dict.fromkeys(product("AB", "XY"), 2))
            self.assertEqual(Counter(k["order"].index(k["expected"]) for k in group), {0: 3, 1: 2, 2: 3})

    def test_dispatch_and_integrity(self):
        self.assertEqual(self.engine.sent, [(c["prompt"], []) for c in self.calls])
        self.assertFalse((self.inputs / PRIVATE).exists())
        self.assertEqual(self.manifest["source"], MOCK)
        for folder, budget in ((self.ledger, 96), (self.folder / "wrong", 97)):
            with self.assertRaises(ValueError):
                run(self.inputs, "4b", folder, self.engine, {}, budget)
        for change in (dict(seed=7), dict(block="14b"), dict(retries=1), dict(source=LOCAL),
                       dict(inputs=[]), dict(sampling="other")):
            with self.assertRaises(ValueError):
                validate("4b", self.calls, self.manifest | change)
        with self.assertRaises(ValueError):
            check(self.root, "4b", self.manifest, self.rows[::-1])
        drift = self.folder / "drift"
        shutil.copytree(self.root, drift)
        with (drift / PRIVATE).open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            verify_panel(drift)
        with (drift / PUBLIC).open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            public(drift)
        dest = self.folder / "mock-export"
        record(self.root, "4b", self.ledger, dest)
        with self.assertRaises(ValueError):
            audit(self.root, "4b", dest)

    def test_shortcut_controls_and_direction(self):
        d = observations(self.root, self.rows)
        summary = compare(dict.fromkeys(MODELS, d))
        self.assertFalse(summary["both_primary_pass"])
        self.assertEqual(len(summary["controls"]), 10)
        for name, ctrl in summary["controls"].items():
            expected = 4 if name.startswith("higher_") else 0
            self.assertEqual(ctrl, dict(correct=16, complete=expected))
        rows = deepcopy(self.rows)
        for row, k in zip(rows, self.keys, strict=True):
            row["raw"]["response"]["text"] = d[k["mode"], k["table"], "higher", k["first"]]["expected"]
        stats = score(self.root, rows)["modes"]["plain"]
        self.assertEqual(stats["directions"], {"always_larger": 16})
        self.assertEqual(stats["complete_tables"], [])

    def test_boundary_missing_invalid_and_defer(self):
        rows = deepcopy(self.rows)
        for row, k in zip(rows, self.keys, strict=True):
            row["raw"]["response"]["text"] = "\t" + k["expected"] + "\n"
        perfect = observations(self.root, rows)
        idx = [next(j for j, k in enumerate(self.keys) if k["table"] == i and k["mode"] == "plain")
               for i in range(1, 5)]
        rows[idx[0]].update(state="missing", raw=None)
        seven = observations(self.root, rows)
        rows[idx[1]]["raw"]["response"]["text"] = "A."
        six = observations(self.root, rows)
        self.assertTrue(compare({"4b": seven, "14b": perfect, "gemma": six})["both_primary_pass"])
        test = compare({"4b": six, "14b": seven, "gemma": perfect})
        self.assertEqual(test["primary_screen"], {"4b": False, "14b": True})
        self.assertFalse(test["both_primary_pass"])
        self.assertFalse(test["phase4c_authorized"])
        rows[idx[2]]["raw"]["response"]["text"] = "INSUFFICIENT"
        rows[idx[3]].update(state="interrupted", raw=None)
        stats = score(self.root, rows)["modes"]["plain"]
        self.assertEqual(stats["outcomes"], dict(correct_choice=28, invalid=1, unnecessary_abstention=1,
                                                 missing=1, failed=1))
        self.assertEqual(stats["complete_tables"], [5, 6, 7, 8])

    def test_no_retry_after_transport_failure(self):
        engine, ledger = Fake(), self.folder / "failed"
        engine.failure = TimeoutError
        with self.assertRaises(TimeoutError):
            run(self.inputs, "14b", ledger, engine, {}, 96)
        self.assertEqual(engine.sent, [(c["prompt"], [32]) for c in self.calls[:2]])
        result = record(self.root, "14b", ledger)
        self.assertEqual(result["usage"]["states"], dict(completed=1, failed=1, missing=94))
        self.assertEqual(result["modes"]["plain"]["scheduled"], 32)
