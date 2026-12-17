import unittest
from itertools import product
from benchmark import ROWS, expected, prompt, score


class FixtureTests(unittest.TestCase):
    def test_reversal(self):
        for exclude, winner in [(False, "A"), (True, "B")]:
            ratios = {}
            for line in "AB":
                rows = [r for r in ROWS if r[0] == line and (not exclude or r[1] == "N")]
                ratios[line] = sum(r[3] for r in rows) / sum(r[2] for r in rows)
            self.assertGreater(ratios[winner], ratios["B" if winner == "A" else "A"])
        self.assertEqual(expected(False), "INSUFFICIENT")
        self.assertEqual(expected(True), "B")

    def test_conditions(self):
        variants = set()
        for clear, policy, guided in product((False, True), repeat=3):
            p = prompt(clear, policy, guided)
            self.assertEqual("This site excludes" in p, policy)
            self.assertEqual("filter runs" in p, guided)
            self.assertEqual("L,S,Q,E" in p, not clear)
            variants.add(p)
        self.assertEqual(len(variants), 8)

    def test_actions(self):
        self.assertEqual(score(" B\n", True), "correct")
        self.assertEqual(score("B", False), "incorrect")
        self.assertEqual(score("INSUFFICIENT", False), "correct")
        self.assertEqual(score("INSUFFICIENT", True), "incorrect")
        for reply in ("B because", "A B", "", None, 2):
            self.assertEqual(score(reply, True), "invalid")
