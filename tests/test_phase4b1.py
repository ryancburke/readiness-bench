"""Offline panel verification, synthetic runner checks and boundary tests."""

import io
import json
import re
import shutil
import unittest
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.experiment.pilot import sha
from readiness_bench.phase3g.panel import source
from readiness_bench.phase4b1.analysis import compare, observations, score
from readiness_bench.phase4b1.archive import audit, record
from readiness_bench.phase4b1.dispatch import LOCAL, MOCK, check, replay, run, validate
from readiness_bench.phase4b1.panel import MODELS, PRIVATE, PUBLIC, pin, public, verify_panel
from readiness_bench.phase4b import panel as previous
from tests.phase4b1_independent import parse, schedule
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
            run(cls.inputs, "4b", cls.ledger, cls.engine, {}, 64)
        cls.manifest, cls.rows, _ = replay(cls.inputs, "4b", cls.ledger)

    def test_parent_and_disjoint_rates(self):
        docs = Path(__file__).resolve().parents[1] / "docs/phase4b-evidence"
        for name, digest in pin()["phase4b"].items():
            self.assertEqual(sha((docs / name).read_bytes()), digest)
        old = {row.split()[1] for p, _ in source() for row in p["prompt"].splitlines()[-4:-2]}
        old.update(f"0.{n:03d}" for a, b, _, _ in previous.TABLES for n in (a, b))
        new = {v for c in self.calls for v in re.findall(r"0\.\d{3}", c["prompt"])}
        self.assertEqual(len(new), 16)
        self.assertFalse(old & new)
        self.assertEqual(pin()["required"], 7)
        self.assertEqual(pin()["worker"], {m: previous.pin()["worker"][m] for m in ("4b", "14b")})

    def test_exact_crossing_and_visible_keys(self):
        calls, tables = schedule(self.inputs / PUBLIC)
        self.assertEqual((len(calls), len(tables)), (64, 8))
        old = previous.build()
        old_text = {}
        for p, k in zip(old[PUBLIC].splitlines(), old[PRIVATE].splitlines(), strict=True):
            prev = json.loads(k)
            if prev["mode"] == "plain":
                old_text[prev["table"], prev["direction"], prev["first"]] = json.loads(p)["prompt"]
        layout, pairs = {}, {}
        for p, k in zip(calls, self.keys, strict=True):
            self.assertEqual(set(p), {"call", "prompt", "prompt_sha256", "cap"})
            self.assertEqual(p["call"], k["call"])
            (mode, numbers, d, first), expected = parse(p)
            self.assertEqual((mode, d, first, expected), tuple(k[f] for f in ("mode","direction","first","expected")))
            self.assertEqual(k["gap"], abs(numbers[0] - numbers[1]) * 1000)
            t = k["table"]
            self.assertEqual(layout.setdefault(t, numbers), numbers)
            index = t, d, first
            text = p["prompt"]
            lines = text.splitlines()
            order = "".join(s[0] for s in lines[-1].split("from ")[1].split(".")[0].split(", "))
            self.assertEqual(order, k["order"])
            self.assertCountEqual(order, "ABI")
            masked = re.sub(r"0\.\d{3}", "?", text)
            if mode == "plain":
                self.assertEqual(masked, re.sub(r"0\.\d{3}", "?", old_text[index]))
            else:
                self.assertNotRegex(text, "energy|kg|kWh|eligible|production|intensity")
            pairs[mode, t, d, first] = (lines[1], *lines[4:])
        for t, d, first in old_text:
            self.assertEqual(pairs["plain", t, d, first], pairs["generic", t, d, first])

    def test_balance(self):
        for mode, direction, first in product(("plain", "generic"), ("higher", "lower"), "AB"):
            group = [k for k in self.keys if (k["mode"], k["direction"], k["first"]) == (mode, direction, first)]
            self.assertEqual(Counter((k["expected"], k["gap"]) for k in group),
                             dict.fromkeys(product("AB", (7, 315)), 2))
            self.assertEqual(Counter(k["order"].index(k["expected"]) for k in group), {0: 3, 1: 2, 2: 3})
            self.assertEqual(Counter((k["order"], k["expected"]) for k in group),
                             dict.fromkeys(product(("ABI", "BIA", "IBA", "AIB"), "AB"), 1))

    def test_dispatch_and_integrity(self):
        self.assertEqual(self.engine.sent, [(c["prompt"], []) for c in self.calls])
        self.assertFalse((self.inputs / PRIVATE).exists())
        self.assertEqual(self.manifest["source"], MOCK)
        for folder, budget in ((self.ledger, 64), (self.folder / "wrong", 65)):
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
        self.assertEqual(stats["numeric_pairs"]["higher"], {"both_correct": 8})
        self.assertEqual(stats["numeric_pairs"]["lower"], {"both_wrong": 8})
        self.assertEqual(stats["directions"], {"always_larger": 16})
        self.assertEqual(stats["complete_tables"], [])

    def test_boundary_missing_invalid_and_defer(self):
        rows = deepcopy(self.rows)
        for row, k in zip(rows, self.keys, strict=True):
            row["raw"]["response"]["text"] = "\t" + k["expected"] + "\n"
        perfect = observations(self.root, rows)
        idx = [next(j for j, k in enumerate(self.keys) if k["table"] == i and k["mode"] == "plain")
               for i in range(1, 5)]
        rows[idx[0]]["raw"]["response"]["text"] = "INSUFFICIENT"
        seven = observations(self.root, rows)
        rows[idx[1]]["raw"]["response"]["text"] = "A."
        six = observations(self.root, rows)
        self.assertTrue(compare({"4b": seven, "14b": perfect})["both_primary_pass"])
        test = compare({"4b": six, "14b": seven})
        self.assertEqual(test["primary_screen"], {"4b": False, "14b": True})
        self.assertFalse(test["both_primary_pass"])
        self.assertFalse(test["phase4c_authorized"])
        self.assertEqual(test["generic_minus_plain_calls"], {"4b": 2, "14b": 1})
        self.assertEqual(test["difference_14b_minus_4b_calls"], -1)
        self.assertEqual(len(test["complete_tables"]["4b"]["generic"]), 8)
        rows[idx[2]].update(state="missing", raw=None)
        rows[idx[3]].update(state="interrupted", raw=None)
        stats = score(self.root, rows)["modes"]["plain"]
        self.assertEqual(stats["outcomes"], dict(correct_choice=28, invalid=1, unnecessary_abstention=1,
                                                 missing=1, failed=1))
        self.assertEqual(stats["complete_tables"], [5, 6, 7, 8])
        broken = deepcopy(perfect)
        idx = next(k for k in broken if k[0] == "generic")
        broken[idx].update(state="missing", correct=False, action=None, valid=False)
        self.assertFalse(compare({"4b": perfect, "14b": broken})["both_primary_pass"])

    def test_no_retry_after_transport_failure(self):
        engine, ledger = Fake(), self.folder / "failed"
        engine.failure = TimeoutError
        with self.assertRaises(TimeoutError):
            run(self.inputs, "14b", ledger, engine, {}, 64)
        self.assertEqual(engine.sent, [(c["prompt"], [32]) for c in self.calls[:2]])
        result = record(self.root, "14b", ledger)
        self.assertEqual(result["usage"]["states"], dict(completed=1, failed=1, missing=62))
        self.assertEqual(result["modes"]["plain"]["scheduled"], 32)
