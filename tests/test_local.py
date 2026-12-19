"""Synthetic-only tests for Phase 3A. No runtime, network or weights required."""

import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from readiness_bench.experiment.pilot import create, sha
from readiness_bench.local.assets import model_spec, runtime_spec, verify_model
from readiness_bench.local.report import measures
from readiness_bench.local.schedule import design, dry_run, schedule
from readiness_bench.local.trial import SIMULATED, execute, replay
from readiness_bench.local.worker import encode


class Stub:
    """The driver must mark all injected test adapters as simulated."""

    def __init__(self):
        self.sent = []
        self.length = 100
        self.fail_at = None
        self.failure = TimeoutError
        self.override = {}

    def tokenize(self, prompt):
        return dict(prompt_sha256=sha(prompt.encode()), chat_sha256="b" * 64,
                    tokens_sha256="c" * 64, input_tokens=self.length)

    def generate(self, prompt, timeout):
        self.sent.append(prompt)
        if len(self.sent) == self.fail_at:
            raise self.failure()
        result = dict(text="A", finish="stop", input=self.tokenize(prompt),
                      output_tokens=2, peak_bytes=1024)
        if len(self.sent) == 2:
            result.update(self.override)
        return result


class LocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "pilot"
        cls.public = Path(tmp.name) / "public"
        create(cls.root)
        cls.public.mkdir()
        for name in ("manifest.json", "schedule.jsonl", "prompts.jsonl"):
            shutil.copyfile(cls.root / name, cls.public / name)

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "observed"
        self.engine = Stub()

    def dispatch(self, resume=False):
        with redirect_stdout(io.StringIO()):
            return execute(self.public, self.directory, self.engine, {"stub": True}, resume=resume)

    def test_pins_and_panel(self):
        self.assertEqual(len(model_spec()["revision"]), 40)
        self.assertEqual(runtime_spec()["mlx-lm"], "0.28.3")
        with self.assertRaises(ValueError):
            verify_model(self.public)
        plan = dry_run(self.public)
        self.assertEqual(list(plan["conditions"].values()), [24] * 4)
        self.assertTrue(all("supplied" in name for name in plan["conditions"]))
        self.assertFalse((self.public / "private").exists())
        bad = shutil.copytree(self.public, self.directory)
        with (bad / "prompts.jsonl").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            schedule(bad)

    def test_exact_dispatch_no_private_data_and_fixed_controls(self):
        result = self.dispatch()
        expected = [design()["preflight_prompt"]] + [row["prompt"] for row in schedule(self.public)]
        self.assertEqual(self.engine.sent, expected)
        self.assertEqual(result["source"], SIMULATED)
        self.assertEqual(result["completed"], 96)
        with self.assertRaises(FileExistsError):
            self.dispatch()
        self.assertEqual(self.dispatch(True), result)
        summary, rows = replay(self.public, self.directory)
        self.assertEqual(result, summary)
        self.assertEqual(self.engine.sent, expected)
        self.assertTrue(all("prompt" not in row for row in rows))
        stats = measures(self.root, rows)
        self.assertEqual(stats["action_or_unavailable"], {"A": 96})
        self.assertEqual(stats["by_task"]["decision"]["correct_choice"], 48)
        self.assertEqual(stats["review_flags"], [])
        self.assertEqual(stats["guidance_supplied"]["all_scheduled"]["first_gain_pp"]["estimate"], 0)
        self.assertEqual(stats["input_tokens_completed"]["total"], 9600)
        for rule in ("ignore_policy_all", "ignore_policy_normal_only"):
            self.assertEqual(stats["descriptive_controls"][rule]["correct"], 72)
        with self.assertRaises(ValueError):
            measures(self.root, list(reversed(rows)))

    def test_no_response_repair_or_loss_of_length_capped_text(self):
        self.engine.override = dict(text="A.\n", output_tokens=32, finish="length")
        self.dispatch()
        _, rows = replay(self.public, self.directory)
        self.assertEqual(rows[0]["raw"]["response"]["text"], "A.\n")
        stats = measures(self.root, rows)
        self.assertEqual(stats["length_capped"], [rows[0]["id"]])
        self.assertEqual(stats["action_or_unavailable"]["invalid"], 1)
        self.assertEqual(stats["guidance_supplied"]["valid"]["pairs"], 47)
        self.assertEqual(stats["guidance_supplied"]["all_scheduled"]["pairs"], 48)

    def test_failed_reservation_kept_and_stops_pilot(self):
        self.engine.fail_at = 3
        with self.assertRaises(TimeoutError):
            self.dispatch()
        with self.assertRaises(RuntimeError):
            self.dispatch(True)
        summary, rows = replay(self.public, self.directory)
        self.assertEqual(len(self.engine.sent), 3)
        self.assertEqual((summary["failed"], summary["missing"]), (1, 94))
        self.assertEqual(rows[1]["raw"]["failure"], "TimeoutError")
        stats = measures(self.root, rows)
        self.assertIn("unavailable", stats["review_flags"])
        self.assertEqual(stats["by_task"]["decision"]["scheduled"], 96)

    def test_no_repeat_on_interruption(self):
        self.engine.fail_at, self.engine.failure = 2, KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.dispatch()
        summary = self.dispatch(True)
        self.assertEqual((summary["interrupted"], summary["completed"]), (1, 95))
        self.assertEqual(len(self.engine.sent), 97)

    def test_interrupted_smoke_never_regenerated(self):
        self.engine.fail_at = 1
        with self.assertRaises(TimeoutError):
            self.dispatch()
        with self.assertRaises(FileNotFoundError):
            self.dispatch(True)
        self.assertEqual(len(self.engine.sent), 1)
        self.assertEqual(replay(self.public, self.directory)[0]["missing"], 96)

    def test_context_limit_stops_before_first_generation(self):
        self.engine.length = 2017
        with self.assertRaisesRegex(ValueError, "context"):
            self.dispatch()
        self.assertEqual(self.engine.sent, [])

    def test_input_drift_during_generation_consumes_slot(self):
        self.engine.override["input"] = self.engine.tokenize("different prompt")
        with self.assertRaisesRegex(ValueError, "drift"):
            self.dispatch()
        self.assertEqual(replay(self.public, self.directory)[0]["failed"], 1)

    def test_memory_limit_survives_resume(self):
        self.engine.override["peak_bytes"] = (12 << 30) + 1
        with self.assertRaisesRegex(RuntimeError, "memory"):
            self.dispatch()
        with self.assertRaisesRegex(RuntimeError, "memory"):
            self.dispatch(True)
        self.assertEqual(len(self.engine.sent), 2)
        self.assertEqual(replay(self.public, self.directory)[0]["completed"], 1)

    def test_overlong_generation_is_not_resent(self):
        self.engine.override["output_tokens"] = 33
        with self.assertRaisesRegex(ValueError, "output"):
            self.dispatch()
        self.assertEqual(replay(self.public, self.directory)[0]["failed"], 1)

    def test_manifest_tamper_rejected(self):
        self.dispatch()
        path = self.directory / "run.json"
        data = json.loads(path.read_bytes())
        data["identity"]["stub"] = False
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "binding"):
            replay(self.public, self.directory)

    def test_chat_template_rejects_extra_messages(self):
        tokenizer = Mock()
        tokenizer.apply_chat_template.return_value = "system: some other message"
        with self.assertRaisesRegex(ValueError, "template"):
            encode(tokenizer, "hello", 2048, 32)
        self.assertEqual(tokenizer.apply_chat_template.call_args.args[0],
                         [{"role": "user", "content": "hello"}])
