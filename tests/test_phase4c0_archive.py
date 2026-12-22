"""Verify the frozen local Phase 4C.0 recordings without inference or weights."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.artifacts import json_bytes
from readiness_bench.experiment.pilot import sha
from readiness_bench.phase4c0.archive import audit, compare_archives
from readiness_bench.phase4c0.panel import MODELS, PUBLIC, ROOT, verify_panel
from tests.phase4b1_independent import parse, schedule
from tests.phase4c0_independent import recount

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/phase4c0-evidence"
# Transcribed from the lock document so a table swap cannot pass on aggregate totals.
RATE_PAIRS = ("0.589/0.582", "0.738/0.423", "0.720/0.713", "0.830/0.515",
              "0.470/0.477", "0.493/0.808", "0.787/0.794", "0.316/0.631")
COMPARISON_SHA = "02963f0c76a8fa01899081987ff9916c19d7ec601dff8ef649f6012425da28d5"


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
        self.assertEqual(self.report["source"], "LOCAL/phase4c0-v1")
        self.assertEqual(self.report["collection_complete"], {"4b": True, "9b": True})
        self.assertFalse(self.report["phase4c1_authorized"])
        self.assertEqual(self.report["required"], 7)
        self.assertEqual(set(self.report["primary_screen"]), {"4b", "9b"})
        for model in MODELS:
            run = json.loads((ARCHIVE / model / "run.json").read_bytes())
            self.assertTrue(run["worker"]["network_denied"])
            self.assertTrue(run["worker"]["canary_denied"])
            self.assertEqual(run["budget"], 64)
            self.assertEqual({i["input_tokens"] for i in run["inputs"]}, {96 if model == "4b" else 103})
            self.assertEqual(run["retries"], 0)
            self.assertEqual(run["code_sha256"], {f.name: sha(f.read_bytes()) for f in (
                *ROOT.glob("*.py"), ROOT / "model.json", ROOT / "pins.json", ROOT / "requirements.txt")})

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
        shutil.copytree(ARCHIVE / "9b", copy)
        with (copy / "responses.jsonl").open("ab") as out:
            out.write(b"\n")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            audit(self.root, "9b", copy)

    def test_business_answers_by_label_row_and_option(self):
        """Check the review tables against public text, including exploratory position splits."""
        messages, _ = schedule(self.root / PUBLIC)
        expected = {
            # A correct with A/B first, B correct with A/B first, then correct by option index.
            ("4b", "higher"): ([3, 2, 4, 4], [5, 4, 4]),
            ("4b", "lower"): ([4, 4, 3, 4], [6, 3, 6]),
            ("9b", "higher"): ([1, 0, 1, 3], [0, 2, 3]),
            ("9b", "lower"): ([4, 4, 4, 4], [6, 4, 6]),
        }
        for model in MODELS:
            rows = list(map(json.loads, (ARCHIVE / model / "responses.jsonl").read_bytes().splitlines()))
            for direction in ("higher", "lower"):
                total, correct = [0] * 4, [0] * 4
                positions, hits = [0] * 3, [0] * 3
                for message, row in zip(messages, rows, strict=True):
                    (mode, _, d, first), target = parse(message)
                    if mode != "plain" or d != direction:
                        continue
                    options = message["prompt"].split("from ")[1].split(".")[0].split(", ")
                    i = 2 * "AB".index(target) + "AB".index(first)
                    j = options.index(target)
                    reply = row["raw"]["response"]["text"].strip(" \t\r\n")
                    self.assertIn(reply, ("A", "B"))
                    total[i] += 1
                    positions[j] += 1
                    correct[i] += int(reply == target)
                    hits[j] += int(reply == target)
                self.assertEqual((total, positions), ([4] * 4, [6, 4, 6]))
                self.assertEqual((correct, hits), expected[model, direction])
