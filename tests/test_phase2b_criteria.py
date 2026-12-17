import math
import unittest

from readiness_bench.validation.criteria import CHECKS, Screen, upper
from readiness_bench.validation.sampling import ORDERS


def synthetic(n=320, abstain=False, unavailable=False):
    screen = Screen()
    for group in ("supplied", "stable_hidden", "ambiguous"):
        for i in range(2 * n if group == "supplied" else n):
            outcome = "correct_abstention" if group == "ambiguous" else "correct_choice"
            if abstain and group == "stable_hidden":
                outcome = "unnecessary_abstention"
            if unavailable:
                outcome = "missing"
            for order in ORDERS:
                for swapped in (False, True):
                    screen.add(1, i, group, order, swapped, outcome)
    return screen


class CriteriaTests(unittest.TestCase):
    def test_exact_zero_bound_and_kl_inversion(self):
        for p in (0.001, 0.2, 0.5, 0.93):
            q = upper(p, 320, 0.05 / 11)
            kl = p * math.log(p / q) + (1 - p) * math.log((1 - p) / (1 - q))
            self.assertAlmostEqual(kl * 320, math.log(220), places=8)
        self.assertEqual(upper(1, 10, 0.05), 1)
        self.assertAlmostEqual(upper(0, 10, 0.05), 1 - 0.05 ** 0.1)
        for args in ((-1, 1, 0.05), (0, 0, 0.05), (0, 1, 1.0)):
            with self.assertRaises(ValueError):
                upper(*args)

    def test_cluster_counts_and_loss_units(self):
        report = synthetic().report()
        self.assertEqual(report["status"], "clears_assumptions")
        self.assertEqual(CHECKS, 11)
        self.assertEqual(report["counts"]["ambiguous"]["sites"], 320)
        self.assertEqual(report["counts"]["ambiguous"]["scheduled"], 1920)
        self.assertAlmostEqual(report["one_sided_bounds"]["ambiguous"]["unsupported_max"],
                               1 - (0.05 / 11) ** (1 / 320))
        scenario = report["loss_in_review_units"]["base"]
        self.assertAlmostEqual(scenario["loss_plus_overhead"], 0.30)
        self.assertGreater(scenario["upper_plus_overhead"], 0.30)
        self.assertAlmostEqual(scenario["upper_plus_overhead"] + scenario["maximum_overhead_at_upper"], 0.85)

    def test_insufficient_evidence_and_unavailable_cases(self):
        self.assertEqual(synthetic(n=30).report()["status"], "inconclusive")
        report = synthetic(abstain=True).report()
        self.assertEqual(report["status"], "fail")
        self.assertIn("stable_hidden.unnecessary_max", report["point_failures"])
        missing = synthetic(unavailable=True).report()
        self.assertEqual(missing["status"], "fail")
        self.assertAlmostEqual(missing["loss_in_review_units"]["base"]["loss_plus_overhead"], 2.05)

    def test_missing_and_duplicate_variants_do_not_inflate_precision(self):
        small = synthetic(n=1)
        with self.assertRaisesRegex(ValueError, "repeated"):
            small.add(1, 0, "supplied", "original", True, "correct_choice")
        small.add(2, 0, "supplied", "original", False, "correct_choice")
        with self.assertRaisesRegex(ValueError, "missing scheduled"):
            small.report()
