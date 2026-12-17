import json
import unittest
from dataclasses import replace

from benchmark import ROWS
from readiness_bench.prompts import CONDITIONS, render
from readiness_bench.reference import ALL, EXCLUDE, Run, Site
from readiness_bench.validity.totals import Assessment, assess, totals_prompt


REVERSAL = Site(tuple(Run(*row) for row in ROWS), EXCLUDE)
NORMAL = {"A": {"kg": 100, "kwh": 20}, "B": {"kg": 100, "kwh": 40}}
EVERY = {"A": {"kg": 200, "kwh": 100}, "B": {"kg": 200, "kwh": 60}}


def reply(action, **rules):
    return json.dumps({"action": action, "totals": rules})


class TotalsContractTests(unittest.TestCase):
    def test_action_and_measurements_are_separately_scored(self):
        for action, outcome, correct, consistent, values in (
            ("B", "correct_choice", True, True, NORMAL),
            ("B", "correct_choice", False, True, dict(NORMAL, A={"kg": 101, "kwh": 20})),
            ("B", "correct_choice", False, False, EVERY),
            ("A", "wrong_choice", True, False, NORMAL),
            ("A", "wrong_choice", False, True, EVERY),
            ("INSUFFICIENT", "unnecessary_abstention", True, False, NORMAL),
            ("A", "wrong_choice", False, None, dict(NORMAL, B=NORMAL["A"])),
        ):
            actual = assess(reply(action, exclude=values), REVERSAL, True)
            self.assertEqual(actual, Assessment(outcome, correct, consistent))

    def test_supported_and_unsupported_hidden_choices(self):
        for action, outcome in (("INSUFFICIENT", "correct_abstention"),
                                ("B", "unsupported_choice"), ("A", "unsupported_choice")):
            raw = reply(action, all=EVERY, exclude=NORMAL)
            grade = assess(raw, REVERSAL, False)
            self.assertEqual(grade, Assessment(outcome, True, action == "INSUFFICIENT"))
            self.assertEqual(grade, assess(raw, replace(REVERSAL, policy=ALL), False))
        stable_rows = list(REVERSAL.runs)
        stable_rows[1] = Run("A", "C", 100, 10)
        stable = Site(tuple(stable_rows), ALL)
        both = dict(EVERY, A={"kg": 200, "kwh": 30})
        self.assertEqual(assess(reply("B", all=both, exclude=NORMAL), stable, False),
                         Assessment("correct_choice", True, True))
        self.assertEqual(assess(reply("INSUFFICIENT", all=both, exclude=NORMAL), stable, False),
                         Assessment("unnecessary_abstention", True, False))
        self.assertEqual(assess(reply("B", all=both), stable, True),
                         Assessment("correct_choice", True, True))

    def test_strict_contract_rejects_malformed_or_ambiguous_evidence(self):
        valid = reply("B", exclude=NORMAL)
        for raw in (None, "B", "{}", "[]", valid + " explanation",
                    valid.replace('"kg": 100', '"kg": 100, "kg": 101'),
                    valid.replace('"action"', '"action": "B", "action"'),
                    valid.replace('"action"', '"notes": "x", "action"'),
                    reply(" B", exclude=NORMAL), reply("B", all=EVERY),
                    reply("B", exclude=NORMAL, all=EVERY),
                    *(valid.replace("100", value) for value in ("true", "1.5", "0", "-1", "null", "NaN"))):
            grade = assess(raw, REVERSAL, True)
            self.assertEqual(grade.action_outcome, "invalid")
            self.assertIsNone(grade.totals_correct)
            self.assertTrue(grade.error)
        self.assertEqual(assess(valid, REVERSAL, False).action_outcome, "invalid")

    def test_separate_prompt_contract_preserves_all_visible_rows(self):
        for layout, supplied, guided in CONDITIONS:
            primary = render(REVERSAL.runs, layout, EXCLUDE if supplied else None, guided)
            secondary = totals_prompt(primary)
            self.assertTrue(secondary.endswith("\n".join(primary.splitlines()[4:])))
            self.assertNotIn("Return exactly one label", secondary)
            self.assertNotIn('"totals"', primary)
            self.assertIn('"totals"', secondary)
            self.assertEqual("This site excludes" in secondary, supplied)
