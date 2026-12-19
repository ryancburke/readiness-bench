"""Offline checks for dispatch boundaries, failure accounting and paired scoring."""

import json
import shutil
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.phase3c.analysis import compare, observations, score
from readiness_bench.phase3c.archive import audit, record
from readiness_bench.phase3c.design import BUDGET, TASKS
from readiness_bench.phase3c.dispatch import MOCK, check, replay, run
from readiness_bench.phase3c.panel import PUBLIC, public, verify_panel
from tests.test_comparison import Fake


class ComponentTests(unittest.TestCase):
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

    def test_only_text_and_contract_reach_worker(self):
        self.dispatch("14b")
        self.assertEqual(self.engine.sent, [(r["prompt"], [32]) for r in public(self.root)])
        with self.assertRaises(ValueError):
            self.dispatch("14b")
        path = self.ledger.parent / "archive"
        stats = record(self.root, "14b", self.ledger, path)
        self.assertEqual(stats["source"], MOCK)
        self.assertEqual(stats["usage"]["states"], {"completed": 576})
        self.assertEqual(stats["base"]["missing"]["outcomes"]["unsupported_choice"], 12)
        for t in TASKS:
            if t != "missing":
                self.assertEqual(stats["base"][t]["correct"], 12)
                self.assertEqual(stats["changes"][t]["entity"]["same_line"], 0)
                self.assertEqual(stats["changes"][t]["options"]["same_line"], 8)
        with self.assertRaisesRegex(ValueError, "source"):
            audit(self.root, "14b", path)

    def test_incomplete_block_preserves_reservations(self):
        self.engine.failure = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.dispatch()
        result = record(self.root, "4b", self.ledger)
        self.assertEqual(result["usage"]["states"], {"completed": 1, "interrupted": 1, "missing": 574})
        self.assertEqual(sum(r["scheduled"] for r in result["base"].values()), 288)
        with self.assertRaises(ValueError):
            self.dispatch()
        self.assertEqual(len(self.engine.sent), 2)

    def test_failed_call(self):
        self.engine.failure = TimeoutError
        with self.assertRaises(TimeoutError):
            self.dispatch("14b")
        stats = record(self.root, "14b", self.ledger)
        self.assertEqual(stats["usage"]["states"], {"completed": 1, "failed": 1, "missing": 574})

    def test_fail_closed_before_dispatch(self):
        with self.assertRaises(ValueError):
            self.dispatch(budget=BUDGET + 1)
        with (self.public / PUBLIC).open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            self.dispatch()
        self.assertFalse(self.engine.sent)
        self.assertFalse(self.ledger.exists())

    def test_oracle_and_contrasts(self):
        self.dispatch()
        manifest, rows, _ = replay(self.root, "4b", self.ledger)
        self.assertEqual(self.engine.sent, [(r["prompt"], []) for r in public(self.root)])
        with self.assertRaises(ValueError):
            check(self.root, "4b", manifest, rows[::-1])
        small = observations(self.root, rows)
        for k, r in zip(self.keys, rows, strict=True):
            r["raw"]["response"]["text"] = k["expected"] if k["task"] != "coded" else "invalid"
        large = observations(self.root, rows)
        stats = score(self.root, rows)
        self.assertEqual(stats["base"]["coded"]["outcomes"], {"invalid": 24})
        self.assertEqual(stats["base"]["missing"]["correct"], 24)
        self.assertEqual(stats["changes"]["missing"]["entity"]["ambiguous"]["both_abstain"], 4)
        self.assertEqual(stats["changes"]["missing"]["entity"]["same_line"], 4)
        pairs = compare(small, large)["contrasts_pp"]
        self.assertEqual(pairs["named-coded.14b"]["estimate"], 100)
        self.assertEqual(pairs["named-coded.interaction"]["estimate"], -100)
        self.assertEqual(pairs["coded.14b-4b"]["estimate"], -50)
        self.assertEqual(pairs["rate.14b-4b"]["pairs"]["gain"], 12)
        self.assertTrue(pairs["named-coded.14b"]["constant_resamples"])
        self.assertEqual(pairs["named-coded.14b"]["pairs"]["unavailable"], 24)
