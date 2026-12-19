"""Synthetic-only tests for scheduling, archiving, failures and paired analysis."""

import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.phase3f.analysis import compare, observations, score
from readiness_bench.phase3f.archive import audit, record
from readiness_bench.phase3f.dispatch import LOCAL, MOCK, check, replay, run, validate, worker
from readiness_bench.phase3f.panel import public, verify_panel
from tests.test_comparison import Fake


class ComponentEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.root, cls.inputs = cls.folder / "pilot", cls.folder / "inputs"
        cls.inputs.mkdir()
        verify_panel(cls.root, create=True)
        shutil.copy(cls.root / "prompts.jsonl", cls.inputs)
        cls.calls = public(cls.inputs)
        cls.ledger = cls.folder / "fake"
        cls.engine = Fake()
        with redirect_stdout(io.StringIO()):
            run(cls.inputs, "4b", cls.ledger, cls.engine, {}, 864)
        cls.manifest, cls.rows, _ = replay(cls.inputs, "4b", cls.ledger)

    def test_clean_context_and_reservation_limits(self):
        self.assertEqual(self.engine.sent, [(c["prompt"], []) for c in self.calls])
        self.assertEqual(self.manifest["source"], MOCK)
        self.assertEqual(len(self.rows), 864)
        for ledger, budget in ((self.ledger, 864), (self.folder / "wrong", 865)):
            with self.assertRaises(ValueError):
                run(self.inputs, "4b", ledger, self.engine, {}, budget)
        for model, weights in (("gemma", None), ("14b", None), ("4b", self.inputs)):
            with self.assertRaises(ValueError):
                worker(model, self.inputs, weights)
        for diff in (dict(seed=7), dict(retries=1), dict(memory_budget_gib=24),
                     dict(source=LOCAL), dict(sampling="other")):
            with self.assertRaises(ValueError):
                validate("4b", self.calls, self.manifest | diff)

    def test_refuse_mock_and_bad_receipts(self):
        export = self.folder / "fake-archive"
        args = self.root, "4b", self.ledger, export
        stats = record(*args)
        self.assertEqual(stats["known"]["route"]["correct"], 48)
        self.assertEqual(stats["policy"]["reversal"]["both_known_correct"]["compact"], 0)
        self.assertEqual(stats["decision_to_defer"]["counts"]["compact.reversal"]["line"], 24)
        with self.assertRaises(FileExistsError):
            record(*args)
        with self.assertRaisesRegex(ValueError, "source"):
            audit(self.root, "4b", export)
        with (export / "responses.jsonl").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaisesRegex(ValueError, "digest"):
            audit(self.root, "4b", export)
        for edit in (dict(retry_history=[1]), dict(call="x"),
                     dict(raw=self.rows[0]["raw"] | dict(latency_ms=-1))):
            with self.assertRaises(ValueError):
                check(self.root, "4b", self.manifest, [self.rows[0] | edit, *self.rows[1:]])

    def test_timeout_and_interruption(self):
        for model, failure, state in (("14b", TimeoutError, "failed"), ("gemma", KeyboardInterrupt, "interrupted")):
            engine = Fake()
            engine.failure = failure
            args = self.inputs, model, self.folder / state
            with self.assertRaises(failure):
                run(*args, engine, {}, 864)
            self.assertEqual(engine.sent, [(c["prompt"], [32]) for c in self.calls[:2]])
            manifest, rows, timing = replay(*args)
            check(self.root, model, manifest, rows)
            self.assertEqual(timing["elapsed_s"], None)
            self.assertEqual([r["state"] for r in rows], ["completed", state] + ["missing"] * 862)
            self.assertEqual(score(self.root, rows)["usage"]["states"]["missing"], 862)

    def test_synthetic_scoring_and_stratum_denominators(self):
        keys = list(map(json.loads, (self.root / "private/key.jsonl").read_bytes().splitlines()))
        altered = deepcopy(self.rows)
        for key, row in zip(keys, altered, strict=True):
            # Synthetic tests intentionally fabricate answers in the evaluator only.
            row["raw"]["response"]["text"] = "A!" if key["task"] == "compact" else key["expected"]
        stats = score(self.root, altered)
        self.assertEqual(stats["pairs"]["guided-compact"]["gain"], 96)
        self.assertEqual(stats["known"]["compact"]["unavailable"], 96)
        self.assertEqual(stats["policy"]["stable"]["guided"]["observed"]["all_three_correct"], 24)
        self.assertEqual(stats["presentation"]["single.ALL"]["entity"]["both_correct"], 8)
        self.assertEqual(stats["presentation"]["guided.UNKNOWN"]["options"]["ambiguous"]["both_abstain"], 4)
        constant, mixed = observations(self.root, self.rows), observations(self.root, altered)
        result = compare({"4b": constant, "14b": constant, "gemma": mixed})["contrasts_pp"]
        self.assertEqual(result["reversal"]["matched_sites"], 4)
        self.assertEqual(result["stable"]["sites"], 24)
        self.assertEqual(result["supplied"]["estimates"]["guided-compact.gemma-4b"]["estimate"], 100)
        self.assertEqual(result["supplied"]["estimates"]["single.gemma-14b"]["estimate"], 50)
        self.assertTrue(result["reversal"]["estimates"]["guided.all_three.gemma"]["constant_resamples"])
        self.assertEqual(result["reversal"]["estimates"]["guided.unknown.gemma-4b"]["site_bootstrap_95"],
                         [100, 100])
        with self.assertRaises(ValueError):
            compare({"4b": constant})
