import json
import subprocess
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from readiness_bench.prompts import render
from readiness_bench.reference import ALL, EXCLUDE
from readiness_bench.validation.grading import fault_matrix, grade_record
from readiness_bench.validation.sampling import generate
from readiness_bench.validation.schedule import index, run_controls, validate_batch, write_batch
from readiness_bench.validation.worker import structured
from readiness_bench.validity.totals import totals_prompt


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        all_sites = generate(22001)[0]
        cls.cases = [next(c for c in all_sites if c.arm == "unfiltered" and c.group == group
                          and c.site.policy == rule) for group in ("reversal", "stable")
                     for rule in (ALL, EXCLUDE)]

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "batch"
        write_batch(self.root, self.cases, set())

    def test_isolated_worker_receives_exactly_one_prompt_string_per_line(self):
        with patch("subprocess.run", wraps=subprocess.run) as proc:
            run_controls(self.root)
        self.assertEqual(len(proc.call_args_list), 2)
        for endpoint, call in zip(("exact", "totals"), proc.call_args_list):
            prompts = index(self.root / f"{endpoint}.jsonl", "prompt")
            self.assertEqual(list(map(json.loads, call.kwargs["input"].splitlines())), list(prompts.values()))
            self.assertNotIn(str(self.root), str(call.args))
        rows = validate_batch(self.root, self.cases)
        self.assertEqual(len(rows), 48)
        grades = fault_matrix(rows, index(self.root / "controls/totals.jsonl", "response"))
        self.assertEqual(sum(r["n"] for r in grades), 64)
        for r in grades:
            if r["control"] == "MOCK/wrong_totals":
                self.assertFalse(r["correct_totals"])
                self.assertTrue(r["consistent"])
                self.assertTrue(r["outcome"].startswith("correct"))
            elif r["control"] == "MOCK/wrong_action":
                self.assertTrue(r["correct_totals"])
                self.assertFalse(r["consistent"])
                self.assertIn(r["outcome"], ("unsupported_choice", "wrong_choice"))
            elif r["control"] == "MOCK/duplicate_key":
                self.assertEqual(r["outcome"], "invalid")

    def test_hidden_policy_is_irrelevant_and_perturbations_detected(self):
        run_controls(self.root)
        observed = validate_batch(self.root, self.cases)
        responses = index(self.root / "controls/totals.jsonl", "response")
        for t in observed:
            k, site = t.key, t.case.site
            raw = responses[k.totals]
            obj = json.loads(raw)
            self.assertEqual(set(obj["totals"]), {site.policy} if k.supplied else {ALL, EXCLUDE})
            if not k.supplied:
                other = replace(site, policy=EXCLUDE if site.policy == ALL else ALL)
                self.assertEqual(grade_record(k, site, "totals", {"response": raw}),
                                 grade_record(k, other, "totals", {"response": raw}))
            for rule in obj["totals"]:
                for line in "AB":
                    for unit in ("kg", "kwh"):
                        bad = json.loads(raw)
                        bad["totals"][rule][line][unit] += 1
                        result = grade_record(k, site, "totals", {"response": json.dumps(bad)})
                        self.assertFalse(result.totals_correct)
                        self.assertTrue(result.action_outcome.startswith("correct"))

    def test_reject_modified_or_missing_records(self):
        run_controls(self.root)
        with self.assertRaises(FileExistsError):
            write_batch(self.root, self.cases, set())
        file = self.root / "controls/exact.jsonl"
        file.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            validate_batch(self.root, self.cases)
        text = render(self.cases[0].site.runs, "coded", None, True)
        with self.assertRaises(ValueError):
            structured(text)
        with self.assertRaises(ValueError):
            structured(totals_prompt(text) + "\nexpected=B")
