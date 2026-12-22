"""Verify the frozen local Phase 4B recordings without inference or weights."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.artifacts import json_bytes
from readiness_bench.experiment.pilot import sha
from readiness_bench.phase4b.archive import audit, compare_archives
from readiness_bench.phase4b.panel import MODELS, PUBLIC, ROOT, verify_panel
from tests.phase4b_independent import recount

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/phase4b-evidence"
# Transcribed from the lock document so a table swap cannot pass on aggregate totals.
RATE_PAIRS = ("0.413/0.406", "0.826/0.511", "0.777/0.770", "0.644/0.329",
              "0.539/0.546", "0.357/0.672", "0.861/0.868", "0.588/0.903")
COMPARISON_SHA = "fe9a19425488956aa55c884bd9286448ddd36ab773763d923e36525dbac09781"


class LocalRecordings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)
        cls.report = compare_archives(cls.root, ARCHIVE)
        cls.independent = recount(cls.root / PUBLIC, ARCHIVE)

    def test_locked_comparison_and_collection(self):
        data = (ARCHIVE / "comparison.json").read_bytes()
        self.assertEqual(sha(data), COMPARISON_SHA)
        self.assertEqual(json_bytes(self.report, pretty=True), data)
        self.assertEqual(self.report["source"], "LOCAL/phase4b-v1")
        self.assertFalse(self.report["incomplete_hold"])
        self.assertFalse(self.report["phase4c_authorized"])
        self.assertEqual(self.report["required"], 7)
        self.assertEqual(set(self.report["primary_screen"]), {"4b", "14b"})
        for model in MODELS:
            run = json.loads((ARCHIVE / model / "run.json").read_bytes())
            self.assertTrue(run["worker"]["network_denied"])
            self.assertTrue(run["worker"]["canary_denied"])
            self.assertEqual(run["budget"], 96)
            self.assertEqual(run["retries"], 0)
            self.assertEqual(run["code_sha256"], {f.name: sha(f.read_bytes()) for f in ROOT.glob("*.py")})

    def test_independent_numeric_rescore(self):
        self.assertEqual(json_bytes(self.independent, pretty=True), (ARCHIVE / "independent.json").read_bytes())
        for model, result in self.independent.items():
            score, rows = audit(self.root, model, ARCHIVE / model)
            self.assertEqual(len(rows), 96)
            self.assertEqual(result["states"], {"completed": 96})
            self.assertEqual(score["usage"]["states"], result["states"])
            for mode, totals in result["modes"].items():
                stats = score["modes"][mode]
                self.assertEqual(totals["correct"], stats["correct"])
                self.assertEqual(totals["complete"], len(stats["complete_tables"]))
                self.assertEqual(sum(stats["directions"].values()), 16)
                self.assertEqual(stats["row_order"]["scheduled"], 16)
                self.assertEqual(totals["table_scores"],
                                 {RATE_PAIRS[t["table"] - 1]: t["correct"] for t in stats["tables"]})
                self.assertEqual(stats["complete_tables"], [i for i, pair in enumerate(RATE_PAIRS, 1)
                                                            if totals["table_scores"][pair] == 4])
            plain = result["modes"]["plain"]["complete"]
            self.assertEqual(plain, len(self.report["plain"][model]))
            if model != "gemma":
                self.assertEqual(plain >= 7, self.report["primary_screen"][model])

    def test_altered_archive_rejected(self):
        copy = self.root.parent / "altered"
        shutil.copytree(ARCHIVE / "gemma", copy)
        with (copy / "responses.jsonl").open("ab") as out:
            out.write(b"\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            audit(self.root, "gemma", copy)
