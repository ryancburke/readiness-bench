import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-m", "readiness_bench", *args],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0 if ok else 2, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout if ok else result.stderr

    def test_reproduction_is_byte_identical_and_never_overwrites(self):
        one, two = self.root / "one", self.root / "two"
        stdout = self.cli("reproduce", one)
        self.assertIn("240 unique IDs", stdout)
        self.assertIn("MOCK/oracle  240/240", stdout)
        self.cli("reproduce", two)
        self.assertIn("refusing to overwrite", self.cli("reproduce", one, ok=False))
        def files(root):
            return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}

        self.assertEqual(files(one), files(two))
        self.assertEqual(len(files(one)), 11)

    def test_offline_round_trip_and_comparison(self):
        run = self.root / "dev"
        self.assertIn("development", self.cli("generate", run, "--split", "development"))
        self.assertIn("byte-identical", self.cli("verify", run))
        raw, aligned, out = run / "raw", run / "aligned", run / "report"
        self.cli("replay", run, "--mock", "always-a", "--out", raw)
        self.cli("replay", run, "--recorded", raw, "--out", aligned)
        self.assertEqual(raw.read_bytes(), aligned.read_bytes())
        self.assertIn("refusing to overwrite", self.cli(
            "replay", run, "--mock", "oracle", "--out", raw, ok=False))
        args = ("score", run, aligned, "--compare", raw)
        report = json.loads(self.cli(*args))
        self.assertEqual(report["first"]["source"], "MOCK/always-a")
        self.assertEqual(report["first"]["counts"]["all"]["correct"], 80)
        self.assertEqual(report["first"], report["second"])
        self.assertIn("First minus second gain", self.cli(*args, "--out", out))
        self.assertEqual(json.loads(out.read_bytes()), report)
        self.assertIn("refusing to overwrite", self.cli(*args, "--out", out, ok=False))

    def test_foreign_keys_corrupt_input_and_modified_prompts(self):
        run, other = self.root / "pilot", self.root / "other"
        self.cli("generate", run)
        self.cli("generate", other, "--seed", "102")
        raw, out = other / "raw", run / "out"
        self.cli("replay", other, "--mock", "oracle", "--out", raw)
        self.assertIn("unknown request ID", self.cli("score", run, raw, "--out", out, ok=False))
        raw.write_bytes(raw.read_bytes() * 2)
        self.assertIn("duplicate request ID", self.cli(
            "replay", other, "--recorded", raw, "--out", out, ok=False))
        self.assertFalse(out.exists())
        (run / "prompts.jsonl").write_text("changed")
        self.assertIn("mismatch", self.cli("verify", run, ok=False))
        self.assertIn("mismatch", self.cli("score", run, raw, ok=False))
