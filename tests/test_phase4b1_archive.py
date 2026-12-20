"""Verify the frozen local Phase 4B.1 recordings without inference or weights."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.artifacts import json_bytes
from readiness_bench.experiment.pilot import sha
from readiness_bench.phase4b1.archive import audit, compare_archives
from readiness_bench.phase4b1.panel import MODELS, PUBLIC, ROOT, verify_panel
from tests.phase4b1_independent import recount

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/phase4b1-evidence"
# Transcribed from the lock document so a table swap cannot pass on aggregate totals.
RATE_PAIRS = ("0.428/0.421", "0.827/0.512", "0.724/0.717", "0.681/0.366",
              "0.762/0.769", "0.343/0.658", "0.418/0.425", "0.576/0.891")
COMPARISON_SHA = "be5d2d854a3986516b910f53574a5535663a6f47b2043337ccdb4ed6337bdd70"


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
        self.assertEqual(self.report["source"], "LOCAL/phase4b1-v1")
        self.assertEqual(self.report["collection_complete"], {"4b": True, "14b": True})
        self.assertFalse(self.report["phase4c_authorized"])
        self.assertEqual(self.report["required"], 7)
        self.assertEqual(set(self.report["primary_screen"]), {"4b", "14b"})
        for model in MODELS:
            run = json.loads((ARCHIVE / model / "run.json").read_bytes())
            self.assertTrue(run["worker"]["network_denied"])
            self.assertTrue(run["worker"]["canary_denied"])
            self.assertEqual(run["budget"], 64)
            self.assertEqual({i["input_tokens"] for i in run["inputs"]}, {96 if model == "4b" else 100})
            self.assertEqual(run["retries"], 0)
            self.assertEqual(run["code_sha256"], {f.name: sha(f.read_bytes()) for f in ROOT.glob("*.py")})

    def test_independent_numeric_rescore(self):
        self.assertEqual(json_bytes(self.independent, pretty=True), (ARCHIVE / "independent.json").read_bytes())
        for model, result in self.independent.items():
            score, rows = audit(self.root, model, ARCHIVE / model)
            self.assertEqual(len(rows), 64)
            self.assertEqual(result["states"], {"completed": 64})
            self.assertEqual(score["usage"]["states"], result["states"])
            for mode, totals in result["modes"].items():
                stats = score["modes"][mode]
                self.assertEqual(totals["correct"], stats["correct"])
                self.assertEqual(totals["complete"], len(stats["complete_tables"]))
                self.assertEqual(sum(stats["directions"].values()), 16)
                self.assertEqual(stats["row_order"]["scheduled"], 16)
                for d in ("higher", "lower"):
                    self.assertEqual(totals["directions"][d], stats["by"]["direction"][d]["correct"])
                    self.assertEqual(sum(stats["numeric_pairs"][d].values()), 8)
                self.assertEqual(totals["table_scores"],
                                 {RATE_PAIRS[t["table"] - 1]: t["correct"] for t in stats["tables"]})
                self.assertEqual(stats["complete_tables"], [i for i, pair in enumerate(RATE_PAIRS, 1)
                                                            if totals["table_scores"][pair] == 4])
            plain = result["modes"]["plain"]["complete"]
            self.assertEqual(plain, len(self.report["complete_tables"][model]["plain"]))
            self.assertEqual(plain >= 7, self.report["primary_screen"][model])

    def test_altered_archive_rejected(self):
        copy = self.root.parent / "altered"
        shutil.copytree(ARCHIVE / "14b", copy)
        with (copy / "responses.jsonl").open("ab") as out:
            out.write(b"\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            audit(self.root, "14b", copy)
