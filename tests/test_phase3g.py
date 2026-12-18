"""Synthetic checks of the crossed schedule, isolated runner and evaluation."""

import io
import json
import shutil
import unittest
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from fractions import Fraction
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.sites import ORDERS
from readiness_bench.phase3g.analysis import behavior, observations, score
from readiness_bench.phase3g.archive import audit, record, repeat_check
from readiness_bench.phase3g.dispatch import LOCAL, MOCK, check, replay, run, validate
from readiness_bench.phase3g.panel import CELLS, PRIVATE, PUBLIC, public, source, verify_panel
from tests.test_comparison import Fake


class DirectionTests(unittest.TestCase):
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
            run(cls.inputs, cls.ledger, cls.engine, {}, 576)
        cls.manifest, cls.rows, _ = replay(cls.inputs, cls.ledger)

    def test_exact_interventions_and_visible_references(self):
        old = {p["call"]: (p["prompt"], k) for p, k in source()}
        self.assertEqual(len(old), 144)
        self.assertEqual(len({p["prompt"] for p in self.calls}), 576)
        seen = Counter()
        for p, k in zip(self.calls, self.keys, strict=True):
            self.assertEqual(set(p), {"call", "prompt_sha256", "prompt", "cap"})
            self.assertEqual(p["call"], k["call"])
            self.assertNotIn(p["call"], old)
            before, source_key = old[k["source_call"]]
            self.assertEqual(k["origin"], source_key["rule"])
            self.assertEqual(p["prompt"], before.replace(" higher ", f" {k['direction']} ").replace(
                f"Local rule: {k['origin']}.", f"Local rule: {k['cue']}."))
            lines = p["prompt"].splitlines()
            rates = {l: Fraction(n) for l, n in (row.split() for row in lines[5:7])}
            self.assertNotEqual(rates["A"], rates["B"])
            low, high = sorted(rates, key=rates.get)
            self.assertEqual(k["expected"], high if " higher " in lines[0] else low)
            seen[k["source_call"], k["cue"], k["direction"]] += 1
        self.assertEqual(seen, dict.fromkeys(product(old, ("ALL", "NORMAL"), ("higher", "lower")), 1))

    def test_complete_joint_balance(self):
        self.assertEqual(len(CELLS), 8)
        for o, c, d in CELLS:
            cases = [k for k in self.keys if (k["origin"], k["cue"], k["direction"]) == (o, c, d)]
            self.assertEqual(Counter(k["variant"] for k in cases),
                             dict(base=48, entity=8, options=8, evidence=8))
            self.assertEqual(Counter((k["order"], k["first"], k["expected"], k["stratum"])
                                     for k in cases if k["variant"] == "base"),
                             dict.fromkeys(product(ORDERS, "AB", "AB", ("stable", "reversal")), 1))

    def test_isolation_and_lock(self):
        self.assertEqual(self.engine.sent, [(c["prompt"], [32]) for c in self.calls])
        self.assertEqual(self.manifest["source"], MOCK)
        self.assertFalse((self.inputs / PRIVATE).exists())
        for folder, budget in ((self.ledger, 576), (self.folder / "wrong", 577)):
            with self.assertRaises(ValueError):
                run(self.inputs, folder, self.engine, {}, budget)
        for change in (dict(seed=7), dict(block="4b"), dict(retries=1), dict(source=LOCAL),
                       dict(inputs=[]), dict(sampling="other")):
            with self.assertRaises(ValueError):
                validate(self.calls, self.manifest | change)
        with self.assertRaises(ValueError):
            check(self.root, self.manifest, self.rows[::-1])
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

    def test_pure_label_and_smaller_preference(self):
        folder = self.folder / "mock-archive"
        stats = record(self.root, self.ledger, folder)
        self.assertTrue(all(c["correct"] == 24 for c in stats["base"].values()))
        self.assertTrue(all(c["estimate"] == 0 for c in stats["effects_pp"].values()))
        with self.assertRaises(FileExistsError):
            record(self.root, self.ledger, folder)
        with self.assertRaisesRegex(ValueError, "source"):
            audit(self.root, folder)
        with self.assertRaisesRegex(ValueError, "historical"):
            repeat_check(self.root, folder, folder)
        rows = deepcopy(self.rows)
        for k, r in zip(self.keys, rows, strict=True):
            answer = k["expected"]
            if k["cue"] == "NORMAL" and k["direction"] == "higher":
                answer = "A" if answer == "B" else "B"
            r["raw"]["response"]["text"] = answer
        result = score(self.root, rows)
        self.assertEqual(result["effects_pp"]["higher.cue"]["estimate"], -100)
        self.assertEqual(result["effects_pp"]["higher.origin"]["estimate"], 0)
        self.assertEqual(result["effects_pp"]["joint.cue"]["estimate"], -100)
        self.assertEqual(result["direction_pairs"]["ALL.NORMAL"], {"always_smaller": 48})
        self.assertEqual(result["cue_pairs"]["NORMAL.higher"]["loss"], 48)

    def test_failures_and_abstention_are_distinct(self):
        for exc, state in ((TimeoutError, "failed"), (KeyboardInterrupt, "interrupted")):
            folder, engine = self.folder / state, Fake()
            engine.failure = exc
            with self.assertRaises(exc):
                run(self.inputs, folder, engine, {}, 576)
            manifest, rows, timing = replay(self.inputs, folder)
            check(self.root, manifest, rows)
            self.assertIsNone(timing["elapsed_s"])
            self.assertEqual(Counter(r["state"] for r in rows), {"completed": 1, state: 1, "missing": 574})
        rows = deepcopy(self.rows)
        for row, text in zip(rows[:2], ("A.", "INSUFFICIENT")):
            row["raw"]["response"]["text"] = text
        invalid, defer, line, *_ = observations(self.root, rows).values()
        self.assertEqual(behavior(invalid, defer), "unavailable")
        self.assertEqual(behavior(line, defer), "abstention")
        self.assertFalse(invalid["correct"] or defer["correct"])
