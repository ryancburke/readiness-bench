import json
import tempfile
import unittest
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path
from unittest.mock import patch

from readiness_bench.prompts import render
from readiness_bench.reference import ALL, LINES, POLICIES, stratum, verified_reference
from readiness_bench.validity.generation import DESIGN, DISTRIBUTIONS, STRATA, sample, write_inputs
from readiness_bench.validity.shortcuts import predict


class SamplingTests(unittest.TestCase):
    def test_reference_never_consults_the_shortcut_filter(self):
        with patch("readiness_bench.validity.generation._qualifies",
                   side_effect=AssertionError("filtered reference")):
            cases = sample("reference", 17)
        self.assertTrue(all(c.focus == "reference" and c.tested_rule is None for c in cases))
        self.assertEqual(cases, sample("reference", 17))

    def test_every_seed_and_challenge_slot(self):
        seen = set()
        for distribution, seed in product(DISTRIBUTIONS, DESIGN["development_seeds"]):
            cases = sample(distribution, seed)
            self.assertEqual(len(cases), 96)
            blocks, slots = Counter(), Counter()
            for case in cases:
                site = case.site
                results = verified_reference(site)
                block = (stratum(results), site.policy, results[ALL].winner)
                blocks[block] += 1
                slots[block + (case.focus, case.tested_rule)] += 1
                self.assertEqual(Counter((r.line, r.kind) for r in site.runs),
                                 {("A", "N"): 3, ("B", "N"): 3, ("A", "C"): 2, ("B", "C"): 2})
                self.assertEqual(len({r.kg for r in site.runs}), 10)
                # Even disregarding the line names and order, no duplicate event set.
                events = tuple(sorted((r.kind, r.kg, r.kwh) for r in site.runs))
                self.assertNotIn(events, seen)
                seen.add(events)
                for r in site.runs:
                    self.assertTrue(40 <= r.kg <= 250 and 10 <= r.kwh <= 125)
                    self.assertTrue(10 * r.kg <= 100 * r.kwh <= 120 * r.kg)
                if distribution == "challenge":
                    self.check_focus(case, results[case.tested_rule])
            self.assertEqual(blocks, Counter({cell: 12 for cell in product(STRATA, POLICIES, LINES)}))
            if distribution == "challenge":
                expected = product(STRATA, POLICIES, LINES, DESIGN["focuses"], POLICIES)
                self.assertEqual(slots, Counter(expected))

    def check_focus(self, case, result):
        rule = case.tested_rule
        decisions = predict(render(case.site.runs, "descriptive", rule, False))
        self.assertEqual(decisions["ratio/agree"], result.winner)
        if case.focus == "close":
            gap = abs(Fraction(result.a_kwh, result.a_kg) - Fraction(result.b_kwh, result.b_kg))
            self.assertTrue(0 < gap <= Fraction(1, 50))
        elif case.focus != "unfiltered":
            name = "lowest-production" if case.focus == "production" else case.focus
            self.assertEqual(decisions[f"{name}/agree"], "B" if result.winner == "A" else "A")
            if case.focus == "peak":
                ratios = [Fraction(r.kwh, r.kg) for r in case.site.runs if rule == ALL or r.kind == "N"]
                self.assertEqual(ratios.count(max(ratios)), 1)

    def test_sampling_fails_closed(self):
        with self.assertRaises(ValueError):
            sample("other", 17)
        with patch.dict(DESIGN, max_attempts=1), patch(
                "readiness_bench.validity.generation._qualifies", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "sampling limit"):
                sample("challenge", 17)

    def test_repeatable_and_separate_files(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / name for name in ("one", "two")]
            for path in paths:
                write_inputs(path, "challenge", 21001)
            for name in ("prompts.jsonl", "private/answers.jsonl", "private/sites.jsonl"):
                self.assertEqual((paths[0] / name).read_bytes(), (paths[1] / name).read_bytes())
            with self.assertRaises(FileExistsError):
                write_inputs(paths[0], "challenge", 21002)
            prompts = list(map(json.loads, (paths[0] / "prompts.jsonl").read_bytes().splitlines()))
            self.assertEqual(len({p["id"] for p in prompts}), 768)
            for p in prompts:
                self.assertEqual(set(p), {"id", "prompt"})
                self.assertNotIn(p["id"], p["prompt"])
                self.assertNotIn("challenge", p["prompt"])
