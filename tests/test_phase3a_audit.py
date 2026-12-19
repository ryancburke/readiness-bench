"""Replay a fixed recording of real local inference. Never load a model in the tests."""

import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.experiment.pilot import create
from readiness_bench.phase3a_audit import ARCHIVE, verify, visible_decision


class ArchiveTests(unittest.TestCase):
    def test_archive_replay_and_integrity(self):
        with TemporaryDirectory() as tmp:
            pilot = Path(tmp) / "pilot"
            create(pilot)
            result = verify(pilot)
            self.assertEqual(result["references_verified"], 96)
            self.assertEqual(result["length"], 96)
            self.assertEqual(result["valid"], 0)
            self.assertEqual(result["correct"], 0)
            self.assertEqual(result["first_word"], {"We": 92, "The": 4})
            self.assertTrue(result["score_reproduced"])
            self.assertFalse(result["tokenizer_checked"])
            changed = shutil.copytree(ARCHIVE, Path(tmp) / "changed")
            with (changed / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                verify(pilot, changed)

    def test_reverse_mapping_and_changeover_reversal(self):
        table = (
            "STS codes: Q = normal, P = changeover.\n"
            "X42 = output (kg), X17 = energy (kWh).\n"
            "LN_ID,STS,X17,X42\nA,Q,4,3\nB,Q,3,3\nB,P,9,2\n"
        )
        self.assertEqual(visible_decision(table + "This site includes all runs."), "B")
        self.assertEqual(visible_decision(table + "This site excludes changeovers."), "A")
        with self.assertRaises(ValueError):
            visible_decision(table)
