"""Replay actual Phase 3D receipts and independently reconstruct all visible answers."""

import json
import shutil
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3d.archive import audit, compare_archives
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

    def test_larger_configuration(self):
        stats = self.verify_recording("14b", "6d92fb1eccc33fbd76e655ab089c7d47488f2c06da76d8efb0b8ccdbf609ecc5")
        for rule in ("ALL", "NORMAL", "UNKNOWN"):
            self.assertEqual(stats["base"][f"coded.raw.{rule}"]["actions"], {"A": 48})
        for world in stats["worlds"].values():
            self.assertEqual(world["reversal"]["unknown"]["outcomes"], {"unsupported_choice": 24})
        self.assertEqual(sum(w["reversal"]["both_known_correct"] for w in stats["worlds"].values()), 5)

    def test_paired_contrasts(self):
        small, large = (json.loads((EVIDENCE / m / "run.json").read_bytes()) for m in ("4b", "14b"))
        for k in ("schedule_sha256", "budget", "retries", "seed", "code_sha256", "context_limit"):
            self.assertEqual(small[k], large[k])
        for a, b in zip(small["inputs"], large["inputs"], strict=True):
            self.assertEqual(a["prompt_sha256"], b["prompt_sha256"])
            self.assertEqual(a["input_tokens"] + 4, b["input_tokens"])
        result = compare_archives(self.root, EVIDENCE)
        self.assertEqual(result, json.loads((EVIDENCE / "comparison.json").read_bytes()))
        cols = result["contrasts_pp"]
        self.assertEqual(len(cols), 43)
        self.assertEqual(cols["rates-raw.4b"]["estimate"], 29.6875)
        self.assertEqual(cols["rates-raw.14b"]["estimate"], -0.520833)
        self.assertEqual(cols["rates-raw.interaction"]["estimate"], 30.208333)
        self.assertEqual(cols["substitution"]["pairs"]["gain"], 22)
        self.assertEqual(cols["substitution"]["pairs"]["loss"], 31)
        self.assertTrue(cols["substitution"]["spans_both_signs"])
        self.assertEqual(cols["substitution"]["site_bootstrap_95"], [-23.958333, 5.208333])

    def test_reject_modified_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "archive")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
