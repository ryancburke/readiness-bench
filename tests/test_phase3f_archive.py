"""Replay actual Phase 3F ledgers without inference, weights, credentials or a network."""

import json
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3f.archive import audit, compare_archives
from readiness_bench.phase3f.panel import public, verify_panel
from readiness_bench.phase3f_substitution import compare
from tests.test_phase3f_evidence import read

EVIDENCE = Path(__file__).resolve().parents[1] / "docs" / "phase3f-evidence"
DIGESTS = {
    "4b": "0b9d381b4312ac84963293f8dcc3ddb7ac6d226da9274eadb95fa06d73ac7077",
    "14b": "315857e66cbef2ec31d18bc17be1795aa33096e670f772455d4f5e6d2cb40763",
    "gemma": "f6715b13b7c1b6b2cd812d885e4fd65430e8069fc019769e4722db323ac6d0e2",
}


def load(path):
    return json.loads(path.read_bytes())


class LiveDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)
        cls.texts = public(cls.root)
        cls.keys = list(map(json.loads, (cls.root / "private/key.jsonl").read_bytes().splitlines()))

    def test_digest_identity_receipts_and_visible_answers(self):
        schedules = set()
        for model, expected in DIGESTS.items():
            folder = EVIDENCE / model
            self.assertEqual(digest(folder), expected)
            report, rows = audit(self.root, model, folder)
            manifest = load(folder / "run.json")
            schedules.add(manifest["schedule_sha256"])
            self.assertEqual(manifest["retries"], 0)
            self.assertEqual(report["usage"]["states"], {"completed": 864})
            self.assertEqual(manifest["worker"]["stop_ids"], [1, 106] if model == "gemma" else [151643, 151645])
            lengths, correct, actions = {}, Counter(), Counter()
            for prompt, key, row in zip(self.texts, self.keys, rows, strict=True):
                task, rule = key["task"], key["rule"]
                idx = (key["site"], key["variant"], rule, task)
                lengths[idx] = row["raw"]["input_tokens"]
                choice = row["raw"]["response"]["text"].strip(" \t\r\n")
                target, _, _ = read(prompt["prompt"])
                if key["variant"] == "base":
                    correct[f"{task}.{rule}"] += int(choice == target)
                    if rule != "UNKNOWN":
                        actions[task, choice] += 1
            self.assertEqual(len(lengths), 864)
            for (i, v, r, t), n in lengths.items():
                if t == "guided":
                    self.assertEqual(n, lengths[i, v, r, "compact"])
            self.assertEqual(dict(correct), {k: g["correct"] for k, g in report["base"].items()})
            for t, info in report["known"].items():
                self.assertEqual(info["correct"], correct[t+".ALL"] + correct[t+".NORMAL"])
                for label in ("A", "B", "INSUFFICIENT"):
                    self.assertEqual(info["actions"].get(label, 0), actions[t, label])
        self.assertEqual(len(schedules), 1)

    def test_reconstruct_all_contrasts(self):
        result = compare_archives(self.root, EVIDENCE)
        self.assertEqual(result, load(EVIDENCE / "comparison.json"))
        self.assertEqual(result["digests"], DIGESTS)
        bands = result["contrasts_pp"]
        self.assertEqual([len(bands[k]["estimates"]) for k in ("supplied", "reversal", "stable")],
                         [48, 42, 42])
        effects = bands["supplied"]["estimates"]
        for m in DIGESTS:
            score = load(EVIDENCE / m / "score.json")
            for contrast in ("single-totals", "single-compact", "guided-compact"):
                change = score["pairs"][contrast]
                self.assertEqual(change["completed"], 96)
                self.assertEqual(change["completed_pp"], effects[f"{contrast}.{m}"]["estimate"])

    def test_substitution_direction_and_denominators(self):
        result = compare(self.root, EVIDENCE)
        self.assertEqual(result, load(EVIDENCE / "substitution.json"))
        self.assertEqual(result["digests"], DIGESTS)
        for model, contrasts in result["exploratory"].items():
            for record in contrasts.values():
                baseline = load(EVIDENCE / "4b/score.json")["known"][record["baseline_task"]]
                other = load(EVIDENCE / model / "score.json")["known"][record["alternative_task"]]
                delta = other["correct"] - baseline["correct"]
                self.assertEqual(record["correct"], [baseline["correct"], other["correct"]])
                self.assertEqual(record["paired"]["scheduled"], 96)
                self.assertEqual(record["paired"]["gain"] - record["paired"]["loss"], delta)
                self.assertEqual(record["difference_pp"]["estimate"], round(100 * delta / 96, 6))

    def test_numeric_invalids_and_policy_direction(self):
        def replies(model):
            stream = (EVIDENCE / model / "responses.jsonl").read_bytes().splitlines()
            for msg, key, row in zip(self.texts, self.keys, map(json.loads, stream), strict=True):
                yield msg["prompt"], key, row["raw"]["response"]["text"].strip(" \t\r\n")

        invalid = Counter()
        for _, key, choice in replies("4b"):
            if choice not in ("A", "B", "INSUFFICIENT"):
                self.assertEqual(key["task"], "route")
                self.assertTrue(Decimal(choice).is_finite())
                invalid[key["variant"]] += 1
        self.assertEqual(invalid, {"base": 8, "options": 1, "entity": 1, "evidence": 1})
        lower, labels = Counter(), Counter()
        for prompt, key, choice in replies("14b"):
            if key["task"] == "single" and key["rule"] == "NORMAL":
                rates = {line: Decimal(rate) for line, rate in
                         (row.split() for row in prompt.splitlines()[-4:-2])}
                lower[key["variant"]] += int(rates[choice] == min(rates.values()))
                if key["variant"] == "base":
                    labels[choice] += 1
        self.assertEqual(lower, {"base": 46, "entity": 8, "options": 8, "evidence": 7})
        self.assertEqual(labels, {"A": 24, "B": 24})

    def test_gemma_components_and_deferral(self):
        score = load(EVIDENCE / "gemma/score.json")
        self.assertEqual(score["policy"]["reversal"]["both_known_correct"],
                         {"route": 24, "totals": 5, "single": 21, "compact": 2, "guided": 2})
        self.assertEqual(score["pairs"]["single-totals"]["gain"], 40)
        self.assertEqual(score["pairs"]["single-totals"]["loss"], 0)
        self.assertEqual(score["policy"]["reversal"]["guided"]["observed"]["unknown_abstained"], 19)
        self.assertEqual(score["policy"]["stable"]["guided"]["observed"]["unknown_abstained"], 11)
