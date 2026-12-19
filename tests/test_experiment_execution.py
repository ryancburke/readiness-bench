"""Only synthetic MOCK responses. Exercise durable reservations and exact replay."""

import json
import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from readiness_bench.experiment.execution import (
    Config, Mock, Model, Reply, _ledger, _record, _validate_reply, replay, run,
)
from readiness_bench.experiment.pilot import DESIGN, create, public_schedule


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        create(cls.root)
        (cls.root / "private").rename(cls.root / "unmounted")
        cls.config = Config(Model("mixed"), "minimal", 96)

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name) / "run"

    def test_only_one_visible_string_and_replay_no_dispatch(self):
        with patch.object(Mock, "send", return_value=Reply("A")) as send:
            run(self.root, self.directory, self.config, dry_run=True)
            self.assertFalse(self.directory.exists())
            send.assert_not_called()
            result = run(self.root, self.directory, self.config)
            self.assertEqual(send.call_count, 96)
            for call, row in zip(send.call_args_list, public_schedule(self.root, "minimal"), strict=True):
                self.assertEqual(call.args, (row["prompt"],))
                self.assertEqual(call.kwargs, {})
            self.assertEqual(replay(self.root, self.directory)[0], result)
            self.assertEqual(run(self.root, self.directory, self.config, resume=True), result)
            self.assertEqual(send.call_count, 96)

    def test_budget_is_global_including_failures(self):
        cfg = Config(Model("timeout"), "minimal", 7)
        self.assertEqual(run(self.root, self.directory, cfg, stop_after=3)["failed"], 3)
        result = run(self.root, self.directory, cfg, resume=True)
        self.assertEqual((result["attempted"], result["failed"], result["missing"]), (7, 7, 89))
        self.assertTrue(result["budget_exhausted"])
        self.assertEqual(run(self.root, self.directory, cfg, resume=True), result)
        self.assertEqual(replay(self.root, self.directory)[1][0]["raw"]["failure"], "timeout")
        with self.assertRaises(FileExistsError):
            run(self.root, self.directory, cfg)
        zero = run(self.root, self.directory.parent / "zero", replace(cfg, budget=0))
        self.assertEqual(zero["missing"], 96)

    def test_interrupted_while_in_flight_never_reissues(self):
        cfg = replace(self.config, budget=4)
        with patch.object(Mock, "send", side_effect=[Reply("A"), KeyboardInterrupt]):
            with self.assertRaises(KeyboardInterrupt):
                run(self.root, self.directory, cfg)
        self.assertEqual(replay(self.root, self.directory)[0]["interrupted"], 1)
        with patch.object(Mock, "send", side_effect=RuntimeError("test")) as adapter:
            result = run(self.root, self.directory, cfg, resume=True)
            self.assertEqual(adapter.call_count, 2)
        self.assertEqual((result["attempted"], result["failed"], result["interrupted"]), (4, 2, 1))
        self.assertEqual(replay(self.root, self.directory)[1][2]["raw"]["failure"], "adapter/RuntimeError")

    def test_duplicate_writes_changes_and_concurrent_writer_rejected(self):
        run(self.root, self.directory, self.config, stop_after=1)
        original, rows = replay(self.root, self.directory)
        with closing(sqlite3.connect(self.directory / "ledger.sqlite")) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                _record(db, rows[0]["call"], Reply("B"))
            for command in ("INSERT OR REPLACE INTO raw SELECT * FROM raw",
                            "REPLACE INTO binding SELECT * FROM binding",
                            "REPLACE INTO attempts SELECT * FROM attempts", "DELETE FROM raw", "UPDATE raw SET body='fake'", "DELETE FROM attempts"):
                with self.assertRaises(sqlite3.IntegrityError), db:
                    db.execute(command)
        with _ledger(self.directory, (self.directory / "run.json").read_bytes(), write=True):
            with self.assertRaises(BlockingIOError):
                run(self.root, self.directory, self.config, resume=True)
        self.assertEqual(replay(self.root, self.directory)[0], original)

    def test_repeated_identical_prompts_and_deterministic_resume(self):
        cfg = replace(self.config, repeats=2, budget=192)
        run(self.root, self.directory, cfg, stop_after=31)
        resumed = run(self.root, self.directory, cfg, resume=True)
        other = self.directory.parent / "uninterrupted"
        baseline = run(self.root, other, cfg)
        self.assertEqual(resumed["records_sha256"], baseline["records_sha256"])
        rows = replay(self.root, self.directory)[1]
        self.assertEqual(len({r["prompt_sha256"] for r in rows}), 96)
        self.assertEqual(len({r["call"] for r in rows}), 192)
        self.assertIn(" A or B?\n", [r["raw"]["response"] for r in rows])

    def test_staged_schedule_and_metadata(self):
        for bad in (Reply(failure=""), Reply("A", "timeout"), Reply(input_tokens=True),
                    Reply(measured_cost_usd=-1), Reply(latency_ms=float("nan"))):
            with self.assertRaises(ValueError):
                _validate_reply(bad)
        cfg = replace(self.config, budget=240, panel="expanded", staged=True)
        for stage, additional in (("minimal", 96), ("factorial", 96), ("expanded", 48)):
            result = run(self.root, self.directory, cfg, resume=stage != "minimal", stop_after=additional)
            rows = replay(self.root, self.directory)[1]
            done = [r["id"] for r in rows if r["state"] != "missing"]
            self.assertEqual(len(done), result["attempted"])
            self.assertEqual(set(done), {r["id"] for r in public_schedule(self.root, stage)})
        self.assertEqual(len(done), 240)

    def test_config_and_environment_drift(self):
        cfg = self.config
        run(self.root, self.directory, cfg, stop_after=1)
        for override in (dict(model=Model("invalid")), dict(budget=97),
                         dict(repeats=2), dict(panel="factorial")):
            with self.assertRaisesRegex(ValueError, "drift"):
                run(self.root, self.directory, replace(cfg, **override), resume=True)
        for override in (dict(budget=True), dict(budget=-1), dict(repeats=0),
                         dict(model=Model("mixed", provider="other")), dict(model=Model("unrecognised")),
                         dict(model=Model("mixed", tools=True)), dict(model=Model("mixed", context_limit=1))):
            with self.assertRaises(ValueError):
                run(self.root, self.directory, replace(cfg, **override), dry_run=True)
        with patch.dict(DESIGN, seed=888), self.assertRaisesRegex(ValueError, "design drift"):
            run(self.root, self.directory, cfg, resume=True)
        with patch("platform.python_version", return_value="future"), self.assertRaises(ValueError):
            run(self.root, self.directory, cfg, resume=True)
        path = self.directory / "run.json"
        data = json.loads(path.read_bytes())
        data["runtime"]["python"] = "tampered"
        path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        with self.assertRaises(ValueError):
            replay(self.root, self.directory)
