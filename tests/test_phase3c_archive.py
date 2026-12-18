"""Replay archived local observations without using the model runtime."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3c.archive import audit
from readiness_bench.phase3c.panel import PUBLIC, verify_panel
from tests.test_phase3c_evidence import read

EVIDENCE = Path(__file__).resolve().parents[1] / "docs" / "phase3c-evidence"


class ArchivedDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)

    def verify_recording(self, model, expected_digest):
        current = EVIDENCE / model
        prior = EVIDENCE.parent / "phase3b-evidence" / model
        self.assertEqual(digest(current), expected_digest)
        manifest = json.loads((current / "run.json").read_bytes())
        self.assertEqual(manifest["worker"], json.loads((prior / "run.json").read_bytes())["worker"])
        stats, rows = audit(self.root, model, current)
        self.assertEqual(stats["usage"]["states"], {"completed": 576})
        totals = {}
        texts = map(json.loads, (self.root / PUBLIC).read_bytes().splitlines())
        keys = map(json.loads, (self.root / "private/key.jsonl").read_bytes().splitlines())
        for p, k, row in zip(texts, keys, rows, strict=True):
            self.assertEqual((row["call"], row["prompt_sha256"]), (p["call"], p["prompt_sha256"]))
            self.assertEqual(row["retry_history"], [])
            raw = row["raw"]["response"]
            self.assertEqual(raw["finish"], "stop")
            answer = raw["text"].strip(" \t\r\n")
            self.assertIn(answer, ("A", "B", "INSUFFICIENT"))
            expected, _, _ = read(p["prompt"])
            cell = k["task"], k["variant"]
            totals[cell] = totals.get(cell, 0) + int(answer == expected)
        for (task, variant), n in totals.items():
            group = stats["base"][task] if variant == "base" else stats["matched_eight"][task][variant]
            self.assertEqual(n, group["correct"])
        return stats

    def test_baseline(self):
        stats = self.verify_recording("4b", "4a7ffbfd31998f63608f4566d5e5f7983df55e0a779ec71be875040fdff9c06e")
        self.assertEqual(stats["base"]["join"]["correct"], 22)
        self.assertEqual(stats["base"]["dated"]["correct"], 13)
        self.assertEqual(stats["base"]["missing"]["outcomes"]["unsupported_choice"], 12)
        self.assertEqual(stats["changes"]["dated"]["entity"]["same_line"], 2)

    def test_reject_modified_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "recording")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
