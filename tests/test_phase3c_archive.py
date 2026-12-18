"""Replay archived local observations without using the model runtime."""

import json
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3c.archive import audit, compare_archives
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

    def test_larger_model(self):
        stats = self.verify_recording("14b", "e8a9ec46bc71a1fd67c09e67e2843e0940ef4f1e57390e8b5e1405d6c7432bcf")
        for task in ("join", "rate"):
            self.assertEqual(stats["base"][task]["correct"], 24)
            for change in stats["changes"][task].values():
                self.assertEqual(change["both_correct"], 8)
        self.assertEqual(stats["base"]["dated"]["first_entity"], 23)
        self.assertEqual(stats["base"]["sum"]["first_entity"], 24)
        self.assertEqual(stats["changes"]["sum"]["evidence"]["changed"], 6)
        self.assertEqual(stats["base"]["missing"]["outcomes"]["unsupported_choice"], 5)
        self.assertEqual(stats["base"]["missing"]["outcomes"]["unnecessary_abstention"], 2)

    def test_matched_receipts_and_comparison(self):
        small, large = (json.loads((EVIDENCE / m / "run.json").read_bytes()) for m in ("4b", "14b"))
        for field in ("schedule_sha256", "budget", "retries", "seed", "code_sha256", "context_limit"):
            self.assertEqual(small[field], large[field])
        for a, b in zip(small["inputs"], large["inputs"], strict=True):
            self.assertEqual(a["prompt_sha256"], b["prompt_sha256"])
            self.assertEqual(a["input_tokens"] + 4, b["input_tokens"])
        result = compare_archives(self.root, EVIDENCE)
        self.assertEqual(result, json.loads((EVIDENCE / "comparison.json").read_bytes()))
        cols = result["contrasts_pp"]
        self.assertEqual(len(cols), 33)
        self.assertEqual(cols["join-dated.4b"]["estimate"], 37.5)
        self.assertEqual(cols["join-dated.14b"]["pairs"]["gain"], 11)
        self.assertEqual(cols["rate-totals.14b"]["site_bootstrap_95"], [25, 66.666667])
        self.assertTrue(cols["named-coded.14b"]["spans_both_signs"])
        self.assertFalse(cols["rate.14b-4b"]["spans_both_signs"])
        self.assertEqual(cols["R2-R0.interaction"]["estimate"], -4.166667)

    def test_reject_modified_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "recording")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
