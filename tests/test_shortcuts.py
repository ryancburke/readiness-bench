import ast
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from readiness_bench.artifacts import generate, verify
from readiness_bench.prompts import render
from readiness_bench.reference import Run
from readiness_bench.validity import shortcuts
from readiness_bench.validity.shortcuts import ABSTAIN, parse_prompt, predict

ROWS = (
    Run("B", "C", 100, 5), Run("A", "N", 10, 10), Run("B", "N", 80, 40),
    Run("B", "N", 20, 10), Run("A", "N", 190, 50), Run("A", "C", 100, 120),
)


class ShortcutTests(unittest.TestCase):
    def test_phase1_independent_regressions(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "baseline"
            generate(path)
            prompts = map(json.loads, (path / "prompts.jsonl").read_bytes().splitlines())
            predictions = {p["id"]: predict(p["prompt"]) for p in prompts}
            keys = verify(path)
        self.assertEqual(set(predictions), set(keys))
        self.assertEqual(len(keys), 240)
        correct = Counter()
        for rid, choices in predictions.items():
            self.assertEqual(len(choices), 26)
            correct.update(name for name, value in choices.items() if value == keys[rid].expected)
        self.assertEqual(correct["mean/abstain"], 184)
        self.assertEqual(correct["energy/abstain"], 172)
        self.assertEqual(correct["ratio/abstain"], 200)
        self.assertEqual(correct["ratio/agree"], 240)
        for label in ("always-a", "always-b", "always-abstain"):
            self.assertEqual(correct[label], 80)

    def test_visible_information_only(self):
        # The predictor has no project imports, persistent state, or input path.
        tree = ast.parse(Path(shortcuts.__file__).read_text())
        self.assertEqual([n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)],
                         ["fractions", "typing"])
        self.assertEqual({alias.name for n in ast.walk(tree) if isinstance(n, ast.Import)
                          for alias in n.names}, {"json", "sys"})
        prompt = render(ROWS, "coded", None, True)
        with patch("builtins.open", side_effect=AssertionError("unexpected file access")):
            before = predict(prompt)
            predict(render(ROWS, "descriptive", "exclude", True))
            self.assertEqual(before, predict(prompt))
        for value in ({"prompt": prompt}, prompt + "\nanswer=A", prompt + "\nThis site includes all runs.",
                      prompt.replace("N normal", "N mystery"), prompt.replace(",190,", ",-1,"),
                      prompt.replace("A,N,", "Z,N,")):
            with self.assertRaises(ValueError):
                predict(value)

    def test_arithmetic_and_policy_choices(self):
        # Normals A=60/200, B=50/100. All A=180/300, B=55/200.
        shown = predict(render(ROWS, "coded", "exclude", False))
        for method in ("first", "last", "mean", "peak", "energy", "highest-production"):
            self.assertEqual(shown[f"{method}/agree"], "A")
            self.assertEqual(shown[f"{method}/abstain"], "A")
        self.assertEqual(shown["lowest-production/agree"], "B")
        self.assertEqual(shown["ratio/agree"], "B")
        self.assertEqual(shown["ignore-exclusions"], "A")
        self.assertEqual(shown["always-exclude"], "B")
        self.assertEqual(shown["normal-only"], "B")
        self.assertEqual(shown["changeover-only"], "A")
        hidden = predict(render(ROWS, "descriptive", None, True))
        self.assertEqual(hidden["ratio/agree"], ABSTAIN)
        self.assertEqual(hidden["energy/agree"], "A")
        self.assertTrue(all(v == ABSTAIN for k, v in hidden.items() if k.endswith("/abstain")))
        all_runs = predict(render(ROWS, "coded", "all", True))
        self.assertEqual(all_runs["first/agree"], "B")
        self.assertEqual(all_runs["ratio/agree"], "A")
        self.assertEqual(all_runs["normal-only/abstain"], "B")

    def test_visible_rows_policy_order_and_label_symmetries(self):
        for rule in (None, "all", "exclude"):
            prompt = render(ROWS, "coded", rule, False)
            self.assertEqual(parse_prompt(prompt).rows, ROWS)
            self.assertEqual(parse_prompt(prompt).rule, rule)
            original = predict(prompt)
            self.assertEqual(original, predict(render(ROWS, "descriptive", rule, True)))
            swap = {"A": "B", "B": "A", ABSTAIN: ABSTAIN}
            flipped = tuple(r._replace(line=swap[r.line]) for r in ROWS)
            self.assertEqual(predict(render(flipped, "coded", rule, False)),
                             {k: swap[v] if not k.startswith("always-") or k == "always-exclude" else v
                              for k, v in original.items()})
            reverse = predict(render(ROWS[::-1], "coded", rule, False))
            for name in original:
                reverse_name = name.replace("first", "last") if "first" in name else name.replace("last", "first")
                self.assertEqual(original[name], reverse[reverse_name])

    def test_arithmetic_tie_does_not_default_to_a(self):
        tied = (*ROWS[:4], ROWS[4]._replace(kwh=40), ROWS[5])
        result = predict(render(tied, "coded", "exclude", False))
        self.assertEqual(result["energy/abstain"], ABSTAIN)
        self.assertEqual(result["ratio/agree"], "B")
