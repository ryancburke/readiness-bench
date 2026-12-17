import unittest
from collections import Counter
from dataclasses import replace
from unittest.mock import patch

from benchmark import ROWS
from readiness_bench.generation import DESIGN, generate_sites
from readiness_bench.reference import (
    ABSTAIN, ALL, EXCLUDE, LINES, POLICIES, Result, Run, Site, Tie,
    expected_action, python_reference, sql_reference, stratum, verified_reference,
)


FIXTURE = Site(tuple(Run(*row) for row in ROWS), EXCLUDE)


class ReferenceTests(unittest.TestCase):
    def test_hand_checked_reversal(self):
        results = verified_reference(FIXTURE)
        self.assertEqual(results, {
            ALL: Result(200, 100, 200, 60, "A"),
            EXCLUDE: Result(100, 20, 100, 40, "B"),
        })
        self.assertEqual(expected_action(results, None), ABSTAIN)
        self.assertEqual(expected_action(results, ALL), "A")
        self.assertEqual(expected_action(results, EXCLUDE), "B")

    def test_ratio_of_totals_not_mean_of_ratios(self):
        # The two A normal intensities average over 2.5, but 15 / 100 < 80 / 100.
        site = Site((
            Run("A", "N", 1, 5), Run("A", "N", 99, 10), Run("A", "C", 10, 2),
            Run("B", "N", 10, 8), Run("B", "N", 90, 72), Run("B", "C", 20, 16),
        ), ALL)
        results = verified_reference(site)
        self.assertEqual(results[EXCLUDE], Result(100, 15, 100, 80, "B"))
        self.assertEqual(results[ALL], Result(110, 17, 120, 96, "B"))
        self.assertEqual(expected_action(results, None), "B")

    def test_cross_products_one_apart(self):
        # Floats round these two ratios to the same value.
        n = 1_000_000
        runs = [Run("A", "N", n - 1, n - 2), Run("B", "N", n, n - 1)]
        for line in LINES:
            runs.extend([Run(line, "N", n, n)] * 498 + [Run(line, "C", n, n)])
        for result in verified_reference(Site(tuple(runs), ALL)).values():
            self.assertEqual(result.b_kwh * result.a_kg - result.a_kwh * result.b_kg, 1)
            self.assertEqual(result.winner, "B")

    def test_ties_under_either_rule_are_rejected(self):
        for index, energy in ((0, 40), (1, 40)):
            runs = list(FIXTURE.runs)
            runs[index] = runs[index]._replace(kwh=energy)
            for reference in (sql_reference, python_reference):
                with self.assertRaises(Tie):
                    reference(Site(tuple(runs), ALL))

    def test_ambiguous_or_unsafe_inputs(self):
        for values in ({"kg": 0}, {"kg": -1}, {"kwh": 0}, {"kg": True},
                       {"kg": 1.5}, {"kwh": 1_000_001}, {"line": "AB"},
                       {"line": ""}, {"kind": "NC"}, {"kind": "n"}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                Site((FIXTURE.runs[0]._replace(**values), *FIXTURE.runs[1:]), ALL)
        for rows, rule in ((FIXTURE.runs, "both"), (FIXTURE.runs[:3], ALL),
                           (FIXTURE.runs * 251, ALL)):
            with self.assertRaises(ValueError):
                Site(rows, rule)

    def test_verifier_rejects_disagreement_even_with_same_winner(self):
        wrong = sql_reference(FIXTURE)
        wrong[ALL] = wrong[ALL]._replace(b_kg=201)
        with patch("readiness_bench.reference.sql_reference", return_value=wrong):
            with self.assertRaisesRegex(ValueError, "disagree"):
                verified_reference(FIXTURE)


class GeneratorTests(unittest.TestCase):
    def test_determinism_and_separation(self):
        pilot, dev = (generate_sites(DESIGN["seeds"][s]) for s in ("pilot", "development"))
        self.assertTrue(set(s.runs for s in pilot).isdisjoint(s.runs for s in dev))
        self.assertEqual(pilot, generate_sites(DESIGN["seeds"]["pilot"]))
        self.assertEqual(generate_sites(43), generate_sites(43))

    def test_design_and_balance(self):
        for seed in (*DESIGN["seeds"].values(), 0, 1, 2):
            sites = generate_sites(seed)
            self.assertEqual(len(sites), 30)
            self.assertEqual(len({s.runs for s in sites}), 30)
            self.assertGreater(len({tuple((r.line, r.kind) for r in s.runs) for s in sites}), 1)
            counts = Counter()
            for site in sites:
                groups = Counter((r.line, r.kind) for r in site.runs)
                self.assertEqual(len(groups), 4)
                self.assertGreaterEqual(min(groups.values()), 2)
                self.assertEqual(len({r.kg for r in site.runs}), len(site.runs))
                results = verified_reference(site)
                for rule in POLICIES:
                    counts[stratum(results), site.policy, rule, results[rule].winner] += 1
            for group, assigned, pairs in (("reversal", ALL, 5), ("reversal", EXCLUDE, 5),
                                           ("stable", ALL, 3), ("stable", EXCLUDE, 2)):
                for rule in POLICIES:
                    for line in LINES:
                        self.assertEqual(counts[group, assigned, rule, line], pairs)

    def test_permutation_and_line_swap(self):
        for site in generate_sites(123):
            results = verified_reference(site)
            permuted = replace(site, runs=site.runs[::-1])
            self.assertEqual(verified_reference(permuted), results)
            flip = {"A": "B", "B": "A", ABSTAIN: ABSTAIN}
            swapped = replace(site, runs=tuple(r._replace(line=flip[r.line]) for r in site.runs))
            other = verified_reference(swapped)
            for policy in (*POLICIES, None):
                self.assertEqual(expected_action(other, policy), flip[expected_action(results, policy)])
