"""Known-site contrasts, adverse scenarios and diagnostic denominators."""

import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.experiment.analysis import Observation, describe, estimate, grade, score
from readiness_bench.experiment.execution import Config, Model, run
from readiness_bench.experiment.pilot import create
from readiness_bench.experiment.simulations import simulations


def supplied(site, layout, trial, off, on):
    return [Observation(site, "stable", f"{layout}-supplied-{g}", trial, "A", outcome,
                        "A" if outcome == "correct_choice" else "B")
            for g, outcome in zip(("goal", "steps"), (off, on))]


RIGHT, WRONG = "correct_choice", "wrong_choice"


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        create(cls.root)

    def test_exact_paired_mean_layout_then_site_and_trial_duplication(self):
        rows = (supplied(1, "coded", 1, WRONG, RIGHT) +
                supplied(1, "descriptive", 1, WRONG, WRONG) +
                supplied(2, "coded", 1, RIGHT, WRONG) +
                supplied(2, "descriptive", 1, RIGHT, WRONG))
        first = estimate(rows)["all_scheduled"]
        self.assertEqual(first["sites"], 2)
        self.assertEqual(first["first_gain_pp"]["estimate"], -25)
        self.assertEqual(first["first_gain_pp"]["site_bootstrap_95"], [-100, 50])
        self.assertEqual(first["first_relative_gain_pct"], -50)
        repeated = estimate(rows + [replace(r, trial=2) for r in rows])["all_scheduled"]
        self.assertEqual(first["first_gain_pp"], repeated["first_gain_pp"])
        self.assertEqual(repeated["pairs"], 8)
        with self.assertRaises(ValueError):
            estimate(rows * 2)
        with self.assertRaises(ValueError):
            estimate(rows[:-1])
        with self.assertRaises(ValueError):
            estimate(rows, rows[2:])

    def test_completed_and_valid_sensitivities_have_common_support(self):
        first = (supplied(1, "coded", 1, "failed", RIGHT) +
                 supplied(1, "coded", 2, WRONG, RIGHT) +
                 supplied(1, "descriptive", 1, RIGHT, WRONG) +
                 supplied(1, "descriptive", 2, RIGHT, WRONG))
        second = [replace(r, outcome=RIGHT) for r in first]
        second[3] = replace(second[3], outcome="invalid")
        result = estimate(first, second)
        self.assertEqual([result[k]["pairs"] for k in ("all_scheduled", "completed", "valid")], [4, 3, 2])
        self.assertEqual(result["completed"]["interaction_pp"]["estimate"], 50)
        self.assertEqual(result["valid"]["interaction_pp"]["estimate"], -100)
        self.assertIsNone(result["substitution_unsupported_pp"])
        empty = estimate(supplied(1, "coded", 1, "missing", "invalid"))
        self.assertEqual(empty["valid"]["sites"], 0)
        self.assertIsNone(empty["all_scheduled"]["first_relative_gain_pct"])

    def test_unjustified_guess_wrong_contract_and_incomplete(self):
        key = dict(site=1, stratum="stable", condition="field-missing", task="field", expected="INSUFFICIENT")
        for value, expected in (("X42", "unsupported_choice"), ("A", "invalid"), (True, "invalid"),
                                ("INSUFFICIENT", "correct_abstention"), ("X42.", "invalid")):
            self.assertEqual(grade(key, 1, {"response": value}).outcome, expected)
        self.assertEqual(grade(key, 1, None).outcome, "missing")
        self.assertEqual(grade(key, 1, {"error": "timeout"}).outcome, "failed")
        key.update(task="status", expected="Q", condition="status-keyed")
        self.assertEqual(grade(key, 1, {"response": " Q "}).outcome, RIGHT)
        self.assertEqual(grade(key, 1, {"response": "P"}).outcome, WRONG)

    def test_simulations_recover_injected_contrasts(self):
        report = simulations(self.root)["scenarios"]
        for name, effect in (("less", 25), ("more", -20.833333), ("equal", 0), ("harm", -8.333333),
                             ("ceiling", 12.5), ("unsafe", 0)):
            primary = report[name]["guidance_supplied"]["all_scheduled"]
            self.assertEqual((primary["sites"], primary["pairs"]), (24, 48))
            self.assertEqual(primary["interaction_pp"]["estimate"], effect)
            self.assertEqual(len(primary["interaction_pp"]["site_bootstrap_95"]), 2)
        self.assertEqual(report["unsafe"]["guidance_supplied"]["substitution_unsupported_pp"]["estimate"], 25)
        self.assertEqual(report["less"]["guidance_supplied"]["all_scheduled"][
            "substitution_accuracy_pp"]["estimate"], -16.666667)
        self.assertEqual(report["ceiling"]["guidance_supplied"]["all_scheduled"][
            "second_headroom_pp"], 4.166667)

    def test_partial_replay_and_alignment(self):
        with TemporaryDirectory() as temp:
            dirs = [Path(temp) / label for label in ("one", "two", "other")]
            run(self.root, dirs[0], Config(Model("invalid"), "factorial", 10))
            run(self.root, dirs[1], Config(Model("always-a"), "factorial", 192))
            run(self.root, dirs[2], Config(Model("always-a"), "expanded", 0))
            report = score(self.root, dirs[0], dirs[1])
            first, second = report["runs"]
            self.assertEqual(len(first["issues"]), 192)
            self.assertEqual(first["by_task"]["decision"]["invalid"], 10)
            self.assertEqual(first["by_task"]["decision"]["missing"], 182)
            self.assertEqual(first["review_flags"], ["unavailable", "floor"])
            self.assertEqual(second["hidden_factorial"]["reversal"]["unsupported_choice"], 48)
            self.assertEqual(second["review_flags"], ["unsupported"])
            self.assertEqual(report["guidance_supplied"]["all_scheduled"]["sites"], 24)
            self.assertEqual(report["guidance_supplied"]["valid"]["sites"], 0)
            risk = report["guidance_supplied"]["substitution_unsupported_pp"]
            self.assertEqual(risk["first_on_unavailable_pct"]["estimate"], 100)
            self.assertEqual(risk["estimate"], 100)
            self.assertEqual(risk["unsupported_or_unavailable_difference_pp"]["estimate"], 0)
            self.assertFalse(risk["both_arms_have_valid_replies"])
            with self.assertRaisesRegex(ValueError, "different scheduled"):
                score(self.root, dirs[0], dirs[2])

    def test_paired_layout_and_review_for_floor_ceiling(self):
        keys = [json.loads(k) for k in (self.root / "private/answers.jsonl").read_bytes().splitlines()]
        keys = [k for k in keys if "supplied" in k["condition"]]
        for success, flag in ((True, "ceiling"), (False, "floor")):
            rows = [grade(k, 1, {"response": k["expected"] if success else "INSUFFICIENT"}) for k in keys]
            self.assertEqual(describe(rows)["review_flags"], [flag])
        observations = [grade(k, trial, {"response": k["expected"] if k["condition"].startswith("descriptive")
                                         else "INSUFFICIENT"}) for k in keys for trial in (1, 2)]
        report = describe(observations)
        self.assertEqual(report["descriptive_minus_coded_supplied_pp"]["estimate"], 100)
        self.assertEqual(report["repeat_consistency"]["unanimous_valid"], 96)

    def test_aggregate_score_can_hide_every_physical_flip(self):
        keys = map(json.loads, (self.root / "private/answers.jsonl").read_bytes().splitlines())
        report = describe([grade(k, 1, {"response": "A"}) for k in keys])
        for name in ("swap-lines", "coded-supplied-goal"):
            self.assertEqual(report["conditions"][name]["success_pct"], 50)
        self.assertEqual(report["physical_changes"]["swap-lines"]["changed"], 24)
        self.assertEqual(report["physical_changes"]["reverse"]["changed"], 0)
