"""Verify the frozen single-model recording without dispatching any prompts."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.label_swap.__main__ import ARCHIVE, audit, digest


class SwapArchiveTests(unittest.TestCase):
    def test_recording_and_triggers(self):
        self.assertEqual(digest(ARCHIVE), "4247e6efee1c777e9892ab5f622a1c95d8eb63528728345c89f18b31aa52fc40")
        previous = json.loads((ARCHIVE.parent / "phase3a1-evidence/run.json").read_bytes())
        current = json.loads((ARCHIVE / "run.json").read_bytes())
        self.assertEqual(current["worker"], previous["worker"])
        report = audit()
        self.assertEqual(report["states"], {"completed": 12})
        self.assertEqual(report["finishes"], {"stop": 12})
        self.assertEqual((report["valid"], report["correct"]), (12, 3))
        self.assertEqual(report["decisive"]["choices"], {"A": 7, "B": 1})
        self.assertEqual(report["decisive"]["consistent"], 1)
        self.assertEqual(report["decisive"]["both_wrong"], 1)
        self.assertEqual(report["ambiguous"]["unsupported"], 4)
        self.assertEqual(report["review_triggers"], ["fewer_than_three_consistent"])

    def test_modified_recording_rejected(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(ARCHIVE, Path(temp) / "copy")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(path)
