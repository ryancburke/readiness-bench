"""Replay the preserved counterbalanced observations with no local model."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import audit, digest
from readiness_bench.comparison.panel import create

EVIDENCE = Path(__file__).resolve().parents[1] / "docs" / "phase3b-evidence"


class PanelArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        create(cls.root)

    def test_baseline_archive_and_worker(self):
        path = EVIDENCE / "4b"
        self.assertEqual(digest(path), "bd9e711a31185d126a41cc92db5994493878cabd81bca825328506fab0716ec3")
        original = json.loads((EVIDENCE.parent / "phase3a-evidence/run.json").read_bytes())
        current = json.loads((path / "run.json").read_bytes())
        self.assertEqual(current["worker"], original["identity"])
        stats, rows = audit(self.root, "4b", path)
        self.assertEqual(len(rows), 288)
        self.assertEqual(stats["usage"]["states"], {"completed": 288})
        self.assertEqual(stats["cells"]["R0_base"]["correct"], 13)
        self.assertEqual(stats["cells"]["R2_base"]["correct"], 11)
        self.assertEqual(stats["preparation_pairs"]["gain"], 1)
        self.assertEqual(stats["preparation_pairs"]["loss"], 3)
        self.assertEqual(sum(r["correct"] for r in stats["cells"].values()), 93)
        self.assertEqual(stats["presentation_changes"]["R2_options"]["action_changed"], 5)
        for v in ("R0", "R2"):
            self.assertEqual(stats["hidden"][f"{v}_reversal"]["outcomes"], {"unsupported_choice": 12})

    def test_reject_modified_archival_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "recording")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
