"""Replay the preserved local calibration without loading a model."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.calibration.__main__ import ARCHIVE, audit


class RecordingTests(unittest.TestCase):
    def test_exact_recording_and_phase3a_worker(self):
        result = audit()
        self.assertEqual(result["verified"], "a0d431d083f617233ecf2b3658638a8daec2086671124c0d56add684a2adf736")
        self.assertEqual(result["states"], {"completed": 60})
        self.assertEqual(result["label_candidate"], "last-32")
        self.assertFalse(result["json_screen"])
        self.assertEqual(list(result["valid"].values()), [12] * 5)
        original = json.loads((ARCHIVE.parent / "phase3a-evidence/run.json").read_bytes())
        current = json.loads((ARCHIVE / "run.json").read_bytes())
        self.assertEqual(original["identity"], current["worker"])

    def test_preserve_caps_and_label_collapse(self):
        replies = {(row["arm"], row["case"]): row["raw"]["response"]["text"]
                   for row in map(json.loads, (ARCHIVE / "responses.jsonl").read_bytes().splitlines())}
        self.assertEqual(len(replies), 60)
        for (arm, case), text in replies.items():
            if arm.endswith("-128"):
                self.assertEqual(text, replies[arm.replace("128", "32"), case])
        self.assertEqual([replies["last-32", f"ratio-{i}"] for i in range(1, 7)], ["A"] * 6)

    def test_changed_evidence_rejected(self):
        with TemporaryDirectory() as temp:
            copy = shutil.copytree(ARCHIVE, Path(temp) / "changed")
            with (copy / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(copy)
