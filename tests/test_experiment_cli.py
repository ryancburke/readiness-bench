"""Black-box smoke test for the dependency-free CLI and staged review."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class ExperimentCLI(unittest.TestCase):
    def invoke(self, *args, success=True):
        result = subprocess.run([sys.executable, "-m", "readiness_bench.experiment", *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout

    def test_end_to_end_and_no_overwrite(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            pilot, directory, report = root / "pilot", root / "mock", root / "report.json"
            self.assertIn("MOCK scenarios verified", self.invoke("reproduce", pilot))
            self.assertIn("1008 admissible worlds", self.invoke("verify", pilot))
            self.invoke("reproduce", pilot, success=False)
            options = ["run", pilot, directory, "--mock", "always-a", "--panel", "expanded", "--staged"]
            self.invoke(*options, success=False)
            options += ["--budget", "240"]
            self.assertTrue(json.loads(self.invoke(*options, "--dry-run"))["dry_run"])
            self.assertFalse(directory.exists())
            self.invoke(*options, "--stop-after", "96")
            self.assertEqual(json.loads(self.invoke("replay", pilot, directory))["missing"], 144)
            initial = json.loads(self.invoke("score", pilot, directory))["runs"][0]
            self.assertEqual(initial["stage_reviews"]["minimal"]["flags"], [])
            self.assertIn("unavailable", initial["stage_reviews"]["factorial"]["flags"])
            self.invoke(*options, "--resume")
            self.invoke("score", pilot, directory, "--out", report)
            self.assertEqual(json.loads(report.read_bytes())["runs"][0]["attempted"], 240)
            self.invoke("replay", pilot, directory, "--out", report, success=False)
            self.assertEqual(len(json.loads(self.invoke("simulate", pilot))["scenarios"]), 6)
