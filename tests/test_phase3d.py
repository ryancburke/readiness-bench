"""Injection tests for Phase 3D without any MLX runtime or generation."""

import json
import shutil
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.phase3d.analysis import compare, observations, score
from readiness_bench.phase3d.archive import audit, record
from readiness_bench.phase3d.design import BUDGET
from readiness_bench.phase3d.dispatch import MOCK, check, replay, run
from readiness_bench.phase3d.panel import PUBLIC, public, verify_panel
from tests.test_comparison import Fake


class Phase3DTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)
        cls.keys = list(map(json.loads, (cls.root / "private/key.jsonl").read_bytes().splitlines()))

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        self.public = folder / "public"
        self.public.mkdir()
        shutil.copyfile(self.root / PUBLIC, self.public / PUBLIC)
        self.ledger = folder / "ledger"
        self.engine = Fake()

    def dispatch(self, model="4b", budget=BUDGET):
        with redirect_stdout(StringIO()):
            run(self.public, model, self.ledger, self.engine, {}, budget)

    def test_constant_action_and_no_mock_promotion(self):
        self.dispatch("14b")
        self.assertEqual(self.engine.sent, [(r["prompt"], [32]) for r in public(self.root)])
        with self.assertRaises(ValueError):
            self.dispatch("14b")
        path = self.ledger.parent / "archive"
        stats = record(self.root, "14b", self.ledger, path)
        self.assertEqual(stats["source"], MOCK)
        self.assertEqual(stats["usage"]["states"], {"completed": 1296})
        for name, row in stats["base"].items():
            self.assertEqual(row["correct"], 12 if name.endswith("UNKNOWN") else 24)
            self.assertEqual(stats["changes"][name]["entity"]["same_line"], 0)
        for group in stats["worlds"].values():
            self.assertEqual(group["reversal"]["both_known_correct"], 0)
            self.assertEqual(group["reversal"]["unknown"]["outcomes"], {"unsupported_choice": 24})
        with self.assertRaisesRegex(ValueError, "source"):
            audit(self.root, "14b", path)

    def test_incomplete_block_preserves_reservations(self):
        self.engine.failure = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.dispatch()
        result = record(self.root, "4b", self.ledger)
        self.assertEqual(result["usage"]["states"], {"completed": 1, "interrupted": 1, "missing": 1294})
        self.assertEqual(sum(r["scheduled"] for r in result["base"].values()), 864)
        with self.assertRaises(ValueError):
            self.dispatch()
        self.assertEqual(len(self.engine.sent), 2)

    def test_failure_and_drift(self):
        with self.assertRaises(ValueError):
            self.dispatch(budget=BUDGET + 1)
        self.engine.failure = TimeoutError
        with self.assertRaises(TimeoutError):
            self.dispatch("14b")
        stats = record(self.root, "14b", self.ledger)
        self.assertEqual(stats["usage"]["states"], {"completed": 1, "failed": 1, "missing": 1294})
        with (self.public / PUBLIC).open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            public(self.public)

    def test_known_effects_and_invalid_output(self):
        self.dispatch()
        manifest, rows, _ = replay(self.root, "4b", self.ledger)
        self.assertEqual(self.engine.sent, [(r["prompt"], []) for r in public(self.root)])
        with self.assertRaises(ValueError):
            check(self.root, "4b", manifest, rows[::-1])
        small = observations(self.root, rows)
        for k, r in zip(self.keys, rows, strict=True):
            r["raw"]["response"]["text"] = k["expected"] if k["schema"] == "named" else "invalid"
        stats = score(self.root, rows)
        self.assertEqual(stats["base"]["coded.raw.NORMAL"]["outcomes"], {"invalid": 48})
        self.assertEqual(stats["worlds"]["named.rates"]["reversal"]["all_three_correct"], 24)
        self.assertEqual(stats["changes"]["named.rates.UNKNOWN"]["entity"]["ambiguous"]["both_abstain"], 4)
        large = observations(self.root, rows)
        deltas = compare(small, large)["contrasts_pp"]
        self.assertEqual(deltas["named-coded.14b"]["estimate"], 100)
        self.assertEqual(deltas["named-coded.interaction"]["estimate"], -100)
        self.assertEqual(deltas["supplied-unknown.4b"]["estimate"], 25)
        self.assertEqual(deltas["rates-raw.14b"]["estimate"], 0)
        self.assertEqual(deltas["substitution"]["estimate"], -50)
        self.assertEqual(deltas["substitution"]["pairs"]["unavailable"], 96)
        self.assertTrue(deltas["named-coded.14b"]["constant_resamples"])
