"""Synthetic checks of the label-swap protocol. No model or credentials required."""

import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.calibration.panel import DIRECTIVES, cases
from readiness_bench.experiment.pilot import sha
from readiness_bench.label_swap.analysis import paired, score, targets
from readiness_bench.label_swap.dispatch import MOCK, replay, run
from readiness_bench.label_swap.panel import BATCHES, FLIP, render, schedule
from readiness_bench.reference import ABSTAIN


class Stub:
    def __init__(self):
        self.sent = []
        self.failure = None

    def tokenize(self, text):
        return dict(prompt_sha256=sha(text.encode()), chat_sha256="b" * 64,
                    tokens_sha256="c" * 64, input_tokens=165)

    def generate(self, text, timeout):
        self.sent.append(text)
        if self.failure and len(self.sent) == 2:
            raise self.failure()
        return dict(input=self.tokenize(text), text="A", finish="stop", output_tokens=2,
                    peak_bytes=1024)


class SwapTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name) / "observed"
        self.engine = Stub()

    def test_exact_permutation_fresh_tables_and_order(self):
        calls = schedule()
        key = targets()
        self.assertEqual([key[c, False] for c in BATCHES], ["A", "B", "A", "B", ABSTAIN, ABSTAIN])
        for half in (calls[:6], calls[6:]):
            self.assertEqual({c["case"] for c in half}, set(BATCHES))
            self.assertEqual(sum(r["swapped"] for r in half), 3)
            self.assertEqual(Counter(key[r["case"], r["swapped"]] for r in half),
                             {"A": 2, "B": 2, ABSTAIN: 2})
        for case in BATCHES:
            base = render(case, False).splitlines()
            swap = render(case, True).splitlines()
            self.assertEqual(base[:2], cases()["ratio-1"].splitlines()[:2])
            self.assertEqual(base[-1], DIRECTIVES["label"])
            self.assertEqual(len(base), 10)
            expected = base[:2] + [FLIP[r[0]] + r[1:] for r in base[2:8]] + base[8:]
            self.assertEqual(swap, expected)
            for lines in (base, swap):
                self.assertNotIn("\n".join(lines[:-1]), cases().values())

    def test_consistent_does_not_imply_correct(self):
        key = targets()
        ideal = paired(key, key)
        self.assertEqual(ideal["review_triggers"], [])
        self.assertEqual(ideal["decisive"]["both_correct"], 4)
        self.assertEqual(ideal["ambiguous"]["both_abstain"], 2)
        inverted = paired({k: FLIP.get(v, v) for k, v in key.items()}, key)
        self.assertEqual(inverted["decisive"]["both_wrong"], 4)
        self.assertEqual(inverted["decisive"]["consistent"], 4)
        self.assertEqual(inverted["decisive"]["both_correct"], 0)

    def test_abstention_unavailable_and_cutoff(self):
        key = targets()
        abstain = paired(dict.fromkeys(key, ABSTAIN), key)
        self.assertEqual(abstain["decisive"]["consistent"], 0)
        self.assertEqual(abstain["review_triggers"], ["fewer_than_three_consistent"])
        answers = key.copy()
        answers["S1", True] = ABSTAIN
        self.assertEqual(paired(answers, key)["review_triggers"], [])
        answers["S2", True] = None
        self.assertEqual(paired(answers, key)["review_triggers"],
                         ["unavailable", "fewer_than_three_consistent"])

    def test_constant_letter_and_position_controls(self):
        run(self.directory, self.engine, {})
        manifest, rows, timing = replay(self.directory)
        result = score(manifest, rows, timing)
        self.assertEqual(result["source"], MOCK)
        self.assertEqual(self.engine.sent, [c["prompt"] for c in schedule()])
        self.assertEqual(result["correct"], 4)
        self.assertEqual(result["valid"], 12)
        self.assertEqual(result["ambiguous"]["unsupported"], 4)
        self.assertEqual(result["decisive"]["consistent"], 0)
        self.assertEqual(result["review_triggers"],
                         ["constant_letter_on_decisive", "fewer_than_three_consistent"])
        self.assertEqual(result["controls"]["first_row"], {"correct": 4, "agreement": 6, "consistent": 4})
        with self.assertRaises(FileExistsError):
            run(self.directory, self.engine, {})
        self.assertEqual(len(self.engine.sent), 12)
        with self.assertRaises(ValueError):
            score(manifest, rows[::-1], timing)
        rows[0]["raw"]["response"]["text"] = "I choose A"
        self.assertEqual(score(manifest, rows, timing)["outcomes"]["invalid"], 1)

    def test_no_retry_after_failure_or_interruption(self):
        for error, state in ((TimeoutError, "failed"), (KeyboardInterrupt, "interrupted")):
            directory = self.directory / state
            engine = Stub()
            engine.failure = error
            with self.assertRaises(error):
                run(directory, engine, {})
            result = score(*replay(directory))
            self.assertEqual(result["states"], {"completed": 1, state: 1, "missing": 10})
            self.assertEqual(result["scheduled"], 12)
            self.assertIn("unavailable", result["review_triggers"])
            self.assertEqual(len(engine.sent), 2)
