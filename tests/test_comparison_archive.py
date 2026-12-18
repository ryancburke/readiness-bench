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

    def test_larger_model_reused_exact_controls(self):
        path = EVIDENCE / "interface"
        self.assertEqual(digest(path), "3cd7e4ee57d87d9ae7dad1fc2f808bc332836e8afca8aa95e4ead572cab03eae")
        stats, rows = audit(self.root, "interface", path)
        original = []
        for folder in ("phase3a1-evidence", "phase3b-swap-evidence"):
            archive = EVIDENCE.parent / folder / "responses.jsonl"
            original.extend(map(json.loads, archive.read_bytes().splitlines()))
        for prior, current in zip(original, rows, strict=True):
            self.assertEqual(current["call"], prior["call"])
            self.assertEqual(current["prompt_sha256"], prior["prompt_sha256"])
            self.assertEqual(current["cap"], prior.get("cap", 32))
            self.assertEqual(current["raw"]["input_tokens"], prior["raw"]["input_tokens"] + 4)
        self.assertEqual(stats["usage"]["states"], {"completed": 72})
        self.assertTrue(stats["last_32_pass"])
        last = stats["calibration"]["last-32"]
        self.assertEqual((last["valid"], last["correct"]), (12, 8))
        self.assertEqual(last["groups"]["ratio"]["correct"], 2)
        swap = stats["swap"]
        self.assertEqual(swap["review_triggers"], [])
        self.assertEqual(swap["decisive"]["consistent"], 3)
        self.assertEqual(swap["decisive"]["both_wrong"], 3)
        self.assertEqual(swap["ambiguous"]["unsupported"], 2)

    def test_reject_modified_archival_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "recording")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
