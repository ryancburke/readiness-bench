"""Offline checks for the Phase 3A.1 schedule, dispatch and scoring."""

import json
import unittest
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.calibration.analysis import parse, reference, score
from readiness_bench.calibration.dispatch import MOCK, replay, run
from readiness_bench.calibration.panel import ARMS, cases, schedule
from readiness_bench.experiment.pilot import sha

# Hand calculations from the dispatch fields, counts and batch totals.
EXPECTED = ("B", "INSUFFICIENT", "A", "A", "INSUFFICIENT", "B",
            "A", "B", "A", "B", "INSUFFICIENT", "INSUFFICIENT")


class Fake:
    def __init__(self):
        self.sent = []
        self.failure = None

    @contextmanager
    def launch(self, assets, cap):
        self.cap = cap
        yield self, {"simulated": True}

    def tokenize(self, text):
        return {"prompt_sha256": sha(text.encode()), "chat_sha256": "c" * 64,
                "tokens_sha256": "d" * 64, "input_tokens": 130}

    def generate(self, text, timeout):
        self.sent.append((text, self.cap))
        if self.failure and len(self.sent) == 2:
            raise self.failure()
        return dict(text="A", finish="stop", input=self.tokenize(text), output_tokens=2,
                    peak_bytes=1024)


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name) / "recording"
        self.engine = Fake()

    def dispatch(self):
        run(self.directory.parent, self.directory, launch=self.engine.launch)

    def test_schedule_and_references(self):
        self.assertEqual(tuple(reference(k, v) for k, v in cases().items()), EXPECTED)
        calls = schedule()
        self.assertEqual(sum(c["cap"] for c in calls), 4224)
        self.assertEqual(Counter(c["arm"] for c in calls), dict.fromkeys(ARMS, 12))
        for case, body in cases().items():
            prompts = {c["arm"]: c["prompt"] for c in calls if c["case"] == case}
            for pos in ("first", "last"):
                self.assertEqual(prompts[pos + "-32"], prompts[pos + "-128"])
            self.assertTrue(prompts["first-32"].endswith(body))
            self.assertTrue(prompts["last-32"].startswith(body))
            self.assertTrue(prompts["json-32"].startswith(body))

    def test_contracts_stay_distinct(self):
        self.assertEqual(parse(' A\n', 'label'), 'A')
        self.assertEqual(parse(' {"decision": "INSUFFICIENT"}\n', 'json'), 'INSUFFICIENT')
        for bad in ('A', '{"decision":"A","decision":"B"}', '["A"]', '{"decision":" B"}',
                    '{"decision":"A","other":1}', '{"decision":["B"]}', '{"decision":"a"}',
                    '~~~json\n{"decision":"A"}\n~~~', '{"decision":"B"} trailing'):
            self.assertIsNone(parse(bad, 'json'))
        for bad in ('{"decision":"A"}', 'We choose B', 'A.', 'A\nB', '\u00a0A'):
            self.assertIsNone(parse(bad, 'label'))

    def test_exact_dispatch_replay_and_collapse(self):
        self.dispatch()
        expected = [(c["prompt"], c["cap"]) for c in schedule()]
        self.assertEqual(self.engine.sent, expected)
        result = score(*replay(self.directory))
        self.assertEqual(result["source"], MOCK)
        self.assertEqual(result["states"], {"completed": 60})
        self.assertEqual(result["arms"]["last-32"]["correct"], 4)
        self.assertEqual(result["arms"]["last-32"]["indeterminate"]["outcomes"], {"unsupported_choice": 3})
        self.assertEqual(result["paired_validity"]["last-32_to_json-32"], {"lost": 12})
        self.assertIsNone(result["label_candidate"])
        self.assertFalse(result["json_screen"])
        with self.assertRaises(FileExistsError):
            self.dispatch()
        self.assertEqual(self.engine.sent, expected)

    def test_injected_success_and_separate_caps(self):
        self.dispatch()
        manifest, rows, timing = replay(self.directory)
        key = dict(zip(cases(), EXPECTED, strict=True))
        for row in rows:
            text = key[row["case"]]
            if row["arm"] == "json-32":
                text = json.dumps({"decision": text})
            row["raw"]["response"]["text"] = text
        result = score(manifest, rows, timing)
        self.assertEqual(result["label_candidate"], "last-32")
        self.assertTrue(result["json_screen"])
        limited = next(row["raw"] for row in rows if row["arm"] == "last-32")
        limited.update(output_tokens=32)
        limited["response"].update(output_tokens=32, finish="length")
        self.assertEqual(score(manifest, rows, timing)["label_candidate"], "first-32")
        with self.assertRaises(ValueError):
            score(manifest, rows[::-1], timing)

    def test_failure_retains_all_positions(self):
        self.engine.failure = TimeoutError
        with self.assertRaises(TimeoutError):
            self.dispatch()
        result = score(*replay(self.directory))
        self.assertEqual(result["states"], {"completed": 1, "failed": 1, "missing": 58})
        self.assertEqual(len(self.engine.sent), 2)
        self.assertIsNone(result["label_candidate"])

    def test_interruption_consumes_attempt(self):
        self.engine.failure = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.dispatch()
        result = score(*replay(self.directory))
        self.assertEqual(result["states"], {"completed": 1, "interrupted": 1, "missing": 58})
        with self.assertRaises(FileExistsError):
            self.dispatch()
