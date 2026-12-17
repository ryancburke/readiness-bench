import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from readiness_bench.artifacts import generate, jsonl
from readiness_bench.scoring import OUTCOMES
from readiness_bench.validity.__main__ import _baseline
from readiness_bench.validity.cues import _held_out
from readiness_bench.validity.evaluation import evaluate, predict_file
from readiness_bench.validity.generation import DESIGN, write_inputs
from readiness_bench.validity.shortcuts import predict


class IsolationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.batch = self.root / "sample"
        write_inputs(self.batch, "challenge", 21001)

    def test_worker_pipe_carries_only_prompt_strings(self):
        rows = [json.loads(line) for line in (self.batch / "prompts.jsonl").read_bytes().splitlines()[:3]]
        inputs = self.root / "public"
        inputs.write_bytes(jsonl(rows))
        output = self.root / "responses"
        with patch("subprocess.run", wraps=subprocess.run) as worker:
            predict_file(inputs, output)
        batch = worker.call_args.kwargs
        self.assertNotIn(str(self.batch), str(worker.call_args.args))
        self.assertEqual(list(map(json.loads, batch["input"].splitlines())), [r["prompt"] for r in rows])
        actual = list(map(json.loads, output.read_bytes().splitlines()))
        self.assertEqual(actual, [{"id": r["id"], "actions": predict(r["prompt"])} for r in rows])
        inputs.write_bytes(jsonl([dict(rows[0], expected="A")]))
        with self.assertRaisesRegex(ValueError, "envelope"):
            predict_file(inputs, self.root / "unexpected")

    def test_corruption_stops_evaluation(self):
        predictions = self.batch / "predictions.jsonl"
        predict_file(self.batch / "prompts.jsonl", predictions)
        self.assertEqual(len(evaluate(self.batch, "challenge", 21001)), 768)
        rows = list(map(json.loads, predictions.read_bytes().splitlines()))
        for altered in (rows[1:], rows + rows[:1], [dict(rows[0], id="foreign"), *rows[1:]]):
            predictions.write_bytes(jsonl(altered))
            with self.assertRaisesRegex(ValueError, "ID"):
                evaluate(self.batch, "challenge", 21001)
        rows[0]["actions"]["always-a"] = "B"
        predictions.write_bytes(jsonl(rows))
        with self.assertRaisesRegex(ValueError, "layout or guidance"):
            evaluate(self.batch, "challenge", 21001)
        rows[0]["actions"]["always-a"] = "A"
        rows[0]["actions"]["first/agree"] = "A or B"
        predictions.write_bytes(jsonl(rows))
        with self.assertRaisesRegex(ValueError, "invalid"):
            evaluate(self.batch, "challenge", 21001)
        sites = self.batch / "private/sites.jsonl"
        raw = list(map(json.loads, sites.read_bytes().splitlines()))
        raw[0]["reference"]["all"]["a_kg"] += 1
        sites.write_bytes(jsonl(raw))
        with self.assertRaisesRegex(ValueError, "totals"):
            evaluate(self.batch, "challenge", 21001)

    def test_pinned_input_copy_does_not_modify_source(self):
        source = self.root / "original"
        generate(source)
        before = {p.relative_to(source): p.read_bytes() for p in source.rglob("*") if p.is_file()}
        copy = self.root / "copy"
        with patch("builtins.print"):
            self.assertEqual(_baseline(copy, source), 721903)
            for name, data in before.items():
                self.assertEqual((copy / name).read_bytes(), data)
                self.assertEqual((source / name).read_bytes(), data)
            (source / "manifest.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "manifest"):
                _baseline(self.root / "bad", source)

    def test_probe_never_fits_on_held_out_seed(self):
        folds = {1: Counter({(True, "seen", "B"): 100, (True, "new", "B"): 100}),
                 2: Counter({(True, "seen", "A"): 1})}
        self.assertEqual(_held_out(folds, 1), (0, 200, 100))
        self.assertEqual(_held_out(folds, 2), (0, 1, 0))


class ReproductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "study"
        cls.command = [sys.executable, "-m", "readiness_bench.validity", "reproduce", cls.root]
        subprocess.run(cls.command, capture_output=True, check=True, timeout=60)

    def report(self, name):
        with (self.root / "reports" / name).open(encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def test_versioned_outputs_and_overwrite_refusal(self):
        attempt = subprocess.run(self.command, text=True, capture_output=True, timeout=10)
        self.assertEqual(attempt.returncode, 2)
        self.assertIn("refusing to overwrite", attempt.stderr)
        path = self.root / "manifest.json"
        manifest = json.loads(path.read_bytes())
        self.assertEqual(manifest["design"], DESIGN)
        self.assertEqual(manifest["sha256"]["phase1/manifest.json"], DESIGN["phase1_manifest_sha256"])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         "759de56489539ca05ad420898bbce6b53e9eb59dd2180f04f4f4c62b1a077ba5")
        for name, digest in manifest["sha256"].items():
            self.assertEqual(hashlib.sha256((self.root / name).read_bytes()).hexdigest(), digest)
        for arm in ("reference", "challenge"):
            self.assertEqual(manifest["counts"][arm], {"sites": 480, "requests": 3840})

    def test_all_conditions_and_hard_cases(self):
        rows = self.report("shortcuts.csv")
        self.assertEqual(len(rows), 14 * 3 * 11 * 26)
        for row in rows:
            self.assertEqual(int(row["scheduled"]), sum(int(row[name]) for name in OUTCOMES))
            if row["strategy"] == "ratio/agree":
                self.assertEqual(row["correct"], row["scheduled"])
        cells = [r for r in rows if r["distribution"] == "challenge" and r["seed"] == "pooled"
                 and r["strategy"] == "ratio/abstain" and r["layout"] != "all" and r["stratum"] != "all"]
        self.assertEqual(len(cells), 16)
        for cell in cells:
            self.assertEqual(cell["scheduled"], "240")
            if cell["policy"] == "withheld":
                key = "correct_abstention" if cell["stratum"] == "reversal" else "unnecessary_abstention"
                self.assertEqual(cell[key], "240")
        review = json.loads((self.root / "reports/review.json").read_bytes())
        self.assertEqual(review["supplied_policy"]["mean"]["positive_seeds"], 5)
        self.assertEqual(review["supplied_policy"]["energy"]["positive_seeds"], 4)
        self.assertEqual(len(review["nuisance_flags"]), 3)
        self.assertEqual(review["minimum_strict_errors_per_12_site_challenge_block"],
                         {"energy": 1, "mean": 1, "peak": 3, "lowest-production": 2})

    def test_margin_decomposition_counts_each_site_once(self):
        counts = Counter()
        for r in self.report("margins.csv"):
            self.assertEqual(int(r["sites"]), sum(int(r[k]) for k in ("correct", "wrong", "abstain")))
            if r["stratum"] == "all" and r["method"] == "lowest-production":
                counts[r["distribution"], r["gap"]] = (int(r["correct"]), int(r["sites"]))
        self.assertEqual(counts["reference", "close"], (27, 64))
        self.assertEqual(counts["reference", "wider"], (255, 416))
        self.assertEqual(counts["challenge", "close"], (63, 135))
        self.assertEqual(counts["challenge", "wider"], (216, 345))

    def test_control_cues_and_reshuffle_share_the_original_schedule(self):
        cues = {(r["distribution"], r["task"], r["feature"]): r
                for r in self.report("cues.csv") if r["seed"] == "pooled"}
        for arm in ("reference", "challenge"):
            for name in ("policy_presence", "format", "identifiers", "observations"):
                self.assertEqual(float(cues[arm, "all", name]["success_pct"]), 50)
            self.assertEqual(float(cues[arm, "all", "unconditional"]["success_pct"]), 37.5)
        sensitivity = self.report("order_sensitivity.csv")
        self.assertEqual(len(sensitivity), 51 * 2 * 2 * 2)
        for row in sensitivity:
            if row["shuffle"] == "0":
                original = cues[row["distribution"], row["task"], row["feature"]]
                self.assertEqual(original["success_pct"], row["success_pct"])
                self.assertEqual(int(original["scheduled"]), int(row["sites"]) * 4)
