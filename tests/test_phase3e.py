"""Offline checks for the new configuration. Mock outputs are never research results."""

import io
import unittest
from collections import Counter
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.panel import interface
from readiness_bench.local.assets import runtime_spec
from readiness_bench.phase3d.panel import verify_panel
from readiness_bench.phase3e.__main__ import stage
from readiness_bench.phase3e.archive import audit, record
from readiness_bench.phase3e.dispatch import LOCAL, MOCK, check, public, replay, run, validate
from readiness_bench.phase3e.runtime import provenance, validate_identity, verify_files
from tests.test_comparison import Fake


class Phase3E(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.pilot = self.root / "pilot"
        self.public = self.root / "public"
        self.ledger = self.root / "ledger"
        verify_panel(self.pilot, create=True)
        stage(self.pilot, self.public)

    def test_schedules_and_tamper(self):
        self.assertEqual({p.name for p in self.public.iterdir()}, {"interface.jsonl", "prompts.jsonl"})
        self.assertEqual(public(self.public, "interface"), interface())
        self.assertEqual(Counter(c["cap"] for c in interface()), {32: 48, 128: 24})
        calls = public(self.public, "panel")
        self.assertEqual(len(calls), 1296)
        self.assertTrue(all(set(c) == {"call", "cap", "prompt", "prompt_sha256"} for c in calls))
        for name, block in (("interface.jsonl", "interface"), ("prompts.jsonl", "panel")):
            with (self.public / name).open("ab") as f:
                f.write(b"\n")
            with self.assertRaises(ValueError):
                public(self.public, block)

    def test_no_model_or_guard_substitution(self):
        with self.assertRaises(ValueError):
            verify_files(self.public)
        valid = provenance() | dict(stop_ids=[1, 106], runtime=runtime_spec(), network_denied=True,
                                    canary_denied=True, device="test", worker_python="3.12")
        validate_identity(valid)
        for k, v in (("revision", "other"), ("files_sha256", {}), ("network_denied", False),
                     ("canary_denied", False), ("stop_ids", [1]), ("runtime", {})):
            with self.assertRaises(ValueError):
                validate_identity(valid | {k: v})

    def test_caps_and_mock_rejection(self):
        engine = Fake()
        args = self.public, "interface", self.ledger
        with self.assertRaises(ValueError):
            run(*args, engine, {}, 71)
        with redirect_stdout(io.StringIO()):
            run(*args, engine, {}, 72)
        self.assertEqual(engine.sent, [(c["prompt"], [c["cap"]]) for c in interface()])
        with self.assertRaises(ValueError):
            run(*args, engine, {}, 72)
        folder = self.root / "archive"
        stats = record(*args, folder)
        self.assertEqual(stats["source"], MOCK)
        self.assertEqual(stats["calibration"]["json-32"]["valid"], 0)
        with self.assertRaises(ValueError):
            audit(self.public, "interface", folder)
        with self.assertRaises(FileExistsError):
            record(*args, folder)
        manifest, rows, _ = replay(*args)
        for change in ({"seed": 1}, {"retries": 1}, {"sampling": "changed"}, {"budget": 71}):
            with self.assertRaises(ValueError):
                validate("interface", interface(), manifest | change)
        with self.assertRaisesRegex(ValueError, "tokenization"):
            worker = provenance() | dict(stop_ids=[1, 106], runtime=runtime_spec(), network_denied=True,
                                         canary_denied=True, device="test", worker_python="3.12")
            validate("interface", interface(), manifest | dict(source=LOCAL, worker=worker))
        rows[0]["raw"]["response"]["output_tokens"] = 129
        with self.assertRaises(ValueError):
            check(self.public, "interface", manifest, rows)

    def test_failures_and_unattempted_slots(self):
        for error, state in ((TimeoutError, "failed"), (KeyboardInterrupt, "interrupted")):
            args = self.public, "panel", self.root / state
            engine = Fake()
            engine.failure = error
            with self.assertRaises(error):
                run(*args, engine, {}, 1296)
            manifest, rows, timing = replay(*args)
            check(self.pilot, "panel", manifest, rows)
            self.assertEqual(Counter(r["state"] for r in rows), {"completed": 1, state: 1, "missing": 1294})
            self.assertEqual(len(engine.sent), 2)
            self.assertIsNone(timing["elapsed_s"])
            self.assertEqual(record(self.pilot, *args[1:])["usage"]["states"]["missing"], 1294)
