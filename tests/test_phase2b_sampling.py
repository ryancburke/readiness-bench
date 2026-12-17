import unittest
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from unittest.mock import patch

from readiness_bench.prompts import render
from readiness_bench.reference import ALL, EXCLUDE, POLICIES, Result, Site, verified_reference
from readiness_bench.validation.sampling import (
    DESIGN, FLIP, ORDERS, bins, check_design, gap, generate, swap,
)
from readiness_bench.validation.worker import actions


class SamplingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = [c for seed in DESIGN["seeds"] for c in generate(seed)[0]]

    def test_all_blocks_match_both_rules_and_every_target_misleads(self):
        check_design(self.cases, DESIGN["seeds"])
        self.assertEqual(len(self.cases), 1920)
        controls = {c.pair: c for c in self.cases if c.arm == "matched"}
        quotas = Counter()
        for case in self.cases:
            if case.arm != "challenge":
                self.assertIsNone(case.focus)
                self.assertIsNone(case.tested)
                continue
            other = controls.pop(case.pair)
            for rule in POLICIES:
                self.assertEqual(case.truth[rule].winner, other.truth[rule].winner)
                self.assertLess(abs(gap(case.truth[rule]) - gap(other.truth[rule])), Fraction(1, 100))
            self.assertLessEqual(max(bins(case.truth)), 20)
            if case.group == "reversal":
                self.assertLessEqual(sum(bins(case.truth)), 22)
            name = case.focus
            if name in ("energy", "lowest-production", "mean", "peak"):
                name += "/abstain"
            prompts = render(case.site.runs, "coded", case.tested, False)
            self.assertEqual(actions(prompts)[name], FLIP[case.truth[case.tested].winner])
            quotas[case.focus, case.tested == case.site.policy] += 1
        self.assertFalse(controls)
        self.assertEqual(set(quotas.values()), {40})

    def test_gap_boundary_uses_integer_ceiling(self):
        results = {ALL: Result(100, 19, 100, 20, "B"),
                   EXCLUDE: Result(10000, 1899, 10000, 2000, "B")}
        self.assertEqual(bins(results), (1, 2))

    def test_independent_draw_streams_and_order_controls(self):
        seed = DESIGN["seeds"][0]
        cases, counts = generate(seed)
        self.assertEqual(cases, [c for c in self.cases if c.seed == seed])
        self.assertEqual(set(counts), {"challenge", "matched", "unfiltered"})
        for c in cases[::7]:
            orders = c.orders()
            self.assertEqual(tuple(orders), ORDERS)
            self.assertEqual(len(set(orders.values())), 3)
            for rows in orders.values():
                self.assertCountEqual(rows, c.site.runs)
                self.assertEqual(verified_reference(Site(rows, c.site.policy)), c.truth)
                self.assertEqual(swap(swap(rows)), rows)
                flipped = verified_reference(Site(swap(rows), c.site.policy))
                for rule in POLICIES:
                    self.assertEqual(flipped[rule].winner, FLIP[c.truth[rule].winner])
        with patch.dict(DESIGN, draw_limit_per_stream=1), self.assertRaises(RuntimeError):
            generate(seed)

    def test_repeated_and_mispaired_sites_are_rejected(self):
        altered = self.cases.copy()
        altered[1] = altered[0]
        with self.assertRaisesRegex(ValueError, "repeated"):
            check_design(altered, DESIGN["seeds"])
        altered = self.cases.copy()
        altered[0] = replace(altered[0], number=999)
        with self.assertRaisesRegex(ValueError, "mismatched"):
            check_design(altered, DESIGN["seeds"])
