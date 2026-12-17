import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from readiness_bench.artifacts import jsonl, write_new
from readiness_bench.validation.analysis import accuracy, compare, margins, presentations, tie_sensitivity
from readiness_bench.validation.associations import audit
from readiness_bench.validation.grading import score
from readiness_bench.validation.review import write_packet
from readiness_bench.validation.runner import digest, verify
from readiness_bench.validation.sampling import DESIGN, generate
from readiness_bench.validation.schedule import Key, index, records, run_controls, validate_batch, write_batch


class OfflineAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "study"
        # This small integration fixture contains both energy and production ties.
        # The full reproduction checks all five seeds together.
        cls.seed = 22004
        cls.cases = generate(cls.seed)[0]
        cls.batch = cls.root / str(cls.seed)
        write_batch(cls.batch, cls.cases, set())
        run_controls(cls.batch)
        cls.rows = validate_batch(cls.batch, cls.cases)
        write_packet(cls.root, cls.rows)
        cls.keys = [Key(**r) for r in records(cls.batch / "private/keys.jsonl")]
        write_new(cls.root / "manifest.json", b"{}")

    def test_strict_gates_and_paired_counts(self):
        with patch.dict(DESIGN, seeds=[self.seed]):
            comparisons, findings = compare(self.rows)
        self.assertGreaterEqual(min(findings["minimum_strict_errors_per_block"].values()), 1)
        for row in comparisons:
            self.assertEqual(row["matched_correct"] - row["challenge_correct"],
                             row["matched_only"] - row["challenge_only"])
        for row in tie_sensitivity(comparisons):
            self.assertEqual(row["correct"] + row["ties"] + row["wrong"], 128)
        pairs, stats = margins(self.cases)
        self.assertEqual(len(pairs), 128)
        self.assertEqual(stats["matched"]["assigned_bands"], stats["challenge"]["assigned_bands"])
        self.assertLess(stats["exclude"]["max_discrepancy"], 0.01)

    def test_transformations_score_physical_actions(self):
        for row in presentations(self.rows):
            if row["method"] == "ratio/agree":
                self.assertEqual(row["physical_changes"], 0)
                self.assertEqual(row["correct"], row["sites"])
            if row["method"] == "always-a" and row["swapped"]:
                self.assertEqual(row["label_only_changes"], row["sites"])
                self.assertEqual(row["order_only_changes"], 0)
            if row["method"] == "mean/agree":
                self.assertEqual(row["physical_changes"], 0)
        for row in accuracy(self.rows):
            if row["policy"] == "withheld" and row["method"] == "ratio/abstain" and row["stratum"] == "all":
                self.assertEqual(row["correct_abstention"], 64)
                self.assertEqual(row["unnecessary_abstention"], 64)

    def test_blind_packet_has_no_keys_or_repeated_cases(self):
        folder = self.root / "review"
        prompts = index(folder / "prompts.jsonl", "prompt")
        blank = index(folder / "blank.jsonl", "response")
        self.assertEqual(len(prompts), 16)
        self.assertEqual(set(prompts), set(blank))
        for obj in blank.values():
            self.assertEqual(obj["action"], "")
            self.assertTrue(all(v is None for lines in obj["totals"].values()
                                for line in lines.values() for v in line.values()))
        keys = [k for k in self.keys if k.totals in prompts]
        self.assertEqual(len({(k.arm, k.number) for k in keys}), 16)
        self.assertEqual(len({(k.arm, k.population) for k in keys}), 9)
        self.assertEqual(Counter(k.layout for k in keys), {"coded": 8, "descriptive": 8})

    def test_review_and_full_schedule_cannot_be_confused(self):
        controls = index(self.batch / "controls/totals.jsonl", "response")
        selected = index(self.root / "review/prompts.jsonl", "prompt")
        recording = self.root / "hand.jsonl"
        write_new(recording, jsonl({"id": rid, "response": json.loads(controls[rid])} for rid in selected))
        with patch.dict(DESIGN, seeds=[self.seed]):
            review = score(self.root, recording, "totals", review=True)
            self.assertEqual(review["correct_action_and_totals"], 16)
            self.assertNotIn("action_screen", review)
            with self.assertRaisesRegex(ValueError, "unknown"):
                score(self.root, recording, "totals")

    def test_missing_failed_and_invalid_count_in_all_scheduled_results(self):
        recording = self.root / "partial.jsonl"
        selected = [k for k in self.keys if k.primary]
        write_new(recording, jsonl([{"id": selected[0].exact, "response": None},
                                    {"id": selected[1].exact, "error": "timeout"}]))
        with patch.dict(DESIGN, seeds=[self.seed]):
            report = score(self.root, recording, "exact")
        self.assertEqual(report["scheduled"], 128 * 12)
        self.assertEqual(report["outcomes"]["missing"], 128 * 12 - 2)
        self.assertEqual(report["outcomes"]["failed"], 1)
        self.assertEqual(report["outcomes"]["invalid"], 1)
        self.assertEqual(report["action_screen"]["status"], "fail")

    def test_cue_folds_are_required(self):
        with self.assertRaisesRegex(ValueError, "missing cue"):
            audit(self.rows)

    def test_blinded_packet_matches_frozen_sites(self):
        # The independent review copy must never gain private fields or change IDs.
        packet = Path(__file__).resolve().parents[1] / "docs/phase2b-review"
        blank = index(packet / "blank.jsonl", "response")
        text = (packet / "worksheet.md").read_text()
        self.assertEqual(len(blank), 16)
        for rid, response in blank.items():
            self.assertEqual(text.count(rid), 1)
            self.assertEqual(response["action"], "")
        self.assertNotIn("stratum", text)
        self.assertNotIn("expected", text)


class ManifestTests(unittest.TestCase):
    def test_artifact_or_manifest_substitution_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            file = path / "data"
            write_new(file, b"abc")
            manifest = path / "manifest.json"
            write_new(manifest, json.dumps({"sha256": {"data": digest(file)}}).encode())
            pin = digest(manifest)
            verify(path, pin)
            file.write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "changed artifact"):
                verify(path, pin)
            manifest.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "unrecognized manifest"):
                verify(path, pin)
