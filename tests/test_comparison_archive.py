"""Replay the preserved counterbalanced observations with no local model."""

import json
import shutil
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import audit, compare_archives, digest
from readiness_bench.comparison.panel import create
from tests.test_comparison_evidence import read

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

    def test_paired_model_receipts(self):
        def manifest(block):
            return json.loads((EVIDENCE / block / "run.json").read_bytes())

        small, large = manifest("4b"), manifest("14b")
        self.assertEqual(large["worker"], manifest("interface")["worker"])
        for field in ("runtime", "device", "worker_python", "stop_ids"):
            self.assertEqual(small["worker"][field], large["worker"][field])
        for field in ("schedule_sha256", "code_sha256", "seed", "context_limit", "budget", "retries"):
            self.assertEqual(small[field], large[field])
        for a, b in zip(small["inputs"], large["inputs"], strict=True):
            self.assertEqual(a["prompt_sha256"], b["prompt_sha256"])
            self.assertEqual(a["input_tokens"] + 4, b["input_tokens"])

    def test_comparison_replays_from_all_three_archives(self):
        saved = json.loads((EVIDENCE / "comparison.json").read_bytes())
        result = compare_archives(self.root, EVIDENCE)
        self.assertEqual(saved, {k: result[k] for k in ("source", "digests", "comparison")})
        self.assertEqual(result["digests"]["14b"], "ddcc3f0537b72cf64b182d5e6e3baaa5c019c5cca17c216df882bd4a8c618eec")
        stats = result["14b"]
        self.assertEqual(stats["usage"]["states"], {"completed": 288})
        self.assertEqual(sum(r["correct"] for r in stats["cells"].values()), 90)
        self.assertEqual(stats["hidden"]["R0_reversal"]["outcomes"]["unsupported_choice"], 6)
        self.assertEqual(stats["hidden"]["R2_reversal"]["outcomes"], {"unsupported_choice": 12})
        self.assertEqual(stats["presentation_changes"]["R0_entity"]["same_physical_choice"], 0)
        self.assertEqual(stats["presentation_changes"]["R2_entity"]["same_physical_choice"], 1)
        self.assertEqual(result["comparison"]["sites"], 24)
        deltas = result["comparison"]["contrasts_pp"]
        self.assertEqual(deltas["preparation_4b_minus_14b"]["estimate"], -8.333333)
        self.assertEqual(deltas["14b_R0_minus_4b_R2"]["estimate"], 4.166667)
        self.assertEqual(deltas["guidance_4b_minus_14b"]["estimate"], -4.166667)
        matched = result["comparison"]["matched_eight_sites_pp"]
        self.assertEqual({k: v["interaction"] for k, v in matched.items()},
                         {"base": 0, "entity": 25, "options": 0, "evidence": -25})
        # A zero baseline is not a strict sign reversal under the frozen rule.
        self.assertEqual(result["comparison"]["sign_reversals"], [])

    def test_choice_patterns_from_prompt_text_and_raw_replies(self):
        def lines(path):
            return list(map(json.loads, path.read_bytes().splitlines()))

        prompts = lines(self.root / "panel.jsonl")
        # Use the key for grouping only. Solve each visible prompt independently.
        groups = lines(self.root / "private/key.jsonl")
        by_order = {}
        for block in ("4b", "14b"):
            rows = lines(EVIDENCE / block / "responses.jsonl")
            letters, hits = Counter(), Counter()
            for prompt, group, row in zip(prompts, groups, rows, strict=True):
                self.assertEqual(prompt["call"], group["call"])
                self.assertEqual(prompt["call"], row["call"])
                expected, _, order = read(prompt["prompt"])
                answer = row["raw"]["response"]["text"].strip(" \t\n\r")
                if group["variant"] in ("base", "steps"):
                    self.assertIn(answer, ("A", "B"))
                    hits[expected] += int(expected == answer)
                if group["variant"] == "base":
                    letters[order] += int(answer == "A")
            by_order[block] = dict(letters)
            self.assertEqual(hits, {"A": 59, "B": 34} if block == "4b" else {"A": 76, "B": 14})
        self.assertEqual(by_order["4b"], {"ABI": 16, "AIB": 14, "BAI": 9, "BIA": 13, "IAB": 9, "IBA": 6})
        self.assertEqual(by_order["14b"], {"ABI": 16, "AIB": 16, "BAI": 16, "BIA": 12, "IAB": 16, "IBA": 1})

    def test_reject_modified_archival_responses(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(EVIDENCE / "4b", Path(temp) / "recording")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.root, "4b", path)
