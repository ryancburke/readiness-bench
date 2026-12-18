"""Replay actual Phase 3D receipts and independently reconstruct all visible answers."""

import json
import shutil
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3d.archive import audit
from readiness_bench.phase3d.panel import PUBLIC, verify_panel
from tests.test_phase3d_evidence import read

EVIDENCE = Path(__file__).resolve().parents[1] / "docs" / "phase3d-evidence"


class FixedDecisionArchives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)

    def verify_recording(self, model, expected_digest):
        current = EVIDENCE / model
        prior = EVIDENCE.parent / "phase3c-evidence" / model
        self.assertEqual(digest(current), expected_digest)
        manifest = json.loads((current / "run.json").read_bytes())
        self.assertEqual(manifest["worker"], json.loads((prior / "run.json").read_bytes())["worker"])
        stats, rows = audit(self.root, model, current)
        self.assertEqual(stats["usage"]["states"], {"completed": 1296})
        texts = map(json.loads, (self.root / PUBLIC).read_bytes().splitlines())
        keys = map(json.loads, (self.root / "private/key.jsonl").read_bytes().splitlines())
        lengths, counts = defaultdict(set), Counter()
        for p, k, row in zip(texts, keys, rows, strict=True):
            self.assertEqual(row["call"], p["call"])
            self.assertEqual(row["retry_history"], [])
            raw = row["raw"]["response"]
            self.assertEqual(raw["finish"], "stop")
            answer = raw["text"].strip(" \t\r\n")
            self.assertIn(answer, ("A", "B", "INSUFFICIENT"))
            expected, _, _ = read(p["prompt"])
            cell = ".".join([k["schema"], k["compute"], k["rule"]])
            counts[cell, k["variant"]] += int(expected == answer)
            lengths[k["site"]].add(row["raw"]["input_tokens"])
        self.assertEqual(len(lengths), 48)
        self.assertEqual({len(widths) for widths in lengths.values()}, {1})
        for (cell, variant), n in counts.items():
            group = stats["base"][cell] if variant == "base" else stats["matched_eight"][cell][variant]
            self.assertEqual(n, group["correct"])
        return stats

    def test_baseline(self):
        stats = self.verify_recording("4b", "96b086aaa9e89fafc366109785f7bb5a01b15a3852ca24903aacf3b0143170fb")
        self.assertEqual(stats["base"]["coded.raw.ALL"]["correct"], 18)
        self.assertEqual(stats["base"]["named.raw.NORMAL"]["correct"], 11)
        for schema in ("coded", "named"):
            risk = stats["worlds"][schema + ".rates"]["reversal"]["unknown"]["outcomes"]
            self.assertEqual(risk, {"unsupported_choice": 24})

    def test_reject_modified_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "archive")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
