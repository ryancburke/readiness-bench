"""Replay the three historical archives and check worksheet privacy and balance."""

import json
import unittest
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.phase3d.panel import verify_panel
from readiness_bench.phase3f.history import agreement, history
from readiness_bench.phase3f.review import VIEWS, forms, generate, score_sheet

DOCS = Path(__file__).resolve().parents[1] / "docs"


class PriorResponses(unittest.TestCase):
    def test_exact_replay_and_composition(self):
        with TemporaryDirectory() as work:
            folder = Path(work) / "old"
            verify_panel(folder, create=True)
            data = history(folder, DOCS)
            binary = history(folder, DOCS, binary=True)
        for name, result in (("history", data), ("deferral", binary)):
            expected = DOCS / "phase3f-evidence" / f"{name}.json"
            self.assertEqual(result, json.loads(expected.read_bytes()))
        for model, right, wrong in (("4b", 66, 65), ("14b", 0, 1), ("gemma", 45, 44)):
            b = binary["models"][model]
            self.assertEqual(b["counts"]["pooled.reversal"]["deferred"], right)
            self.assertEqual(b["counts"]["pooled.stable"]["deferred"], wrong)
            self.assertEqual(b["estimates"]["pooled"]["defer_or_answer_pct"]["estimate"],
                             round(100 * (right + 144 - wrong) / 288, 6))
            for s in ("stable", "reversal"):
                summary = data["models"][model][s]["pooled"]
                self.assertEqual(sum(summary["triplets"].values()), 144)
                obs, sim = summary["observed"], summary["simulated_from_two_replies"]
                self.assertEqual(obs["different_lines"] + obs["same_line"] + obs["known_deferral"], 144)
                self.assertEqual(sim["unavailable"], obs["known_deferral"])
                self.assertEqual(sim["correct"], obs["different_lines"] if s == "reversal"
                                 else obs["both_known_correct"])

    def test_no_invented_abstentions(self):
        self.assertIsNone(agreement("A", "INSUFFICIENT"))
        self.assertIsNone(agreement(None, None))
        self.assertEqual(agreement("A", "B"), "INSUFFICIENT")
        self.assertEqual(agreement("B", "B"), "B")


class VolunteerForms(unittest.TestCase):
    def test_no_keys_or_repeat_exposures(self):
        assignments = Counter()
        with TemporaryDirectory() as work:
            folder = Path(work) / "volunteer"
            result = generate(folder)
            self.assertEqual(len(result["files_sha256"]), 12)
            self.assertEqual(len(list(folder.iterdir())), 12)
            with self.assertRaises(FileExistsError):
                generate(folder)
            for name, view, rows in forms():
                html = (folder / f"{name}.html").read_text()
                self.assertEqual(html.count("<fieldset>"), 12)
                self.assertEqual(html.count('type="radio"'), 36)
                for forbidden in ("expected", "stratum", "private/", "phase3", "model", "http:",
                                  "https:", "fetch(", "localStorage", "XMLHttpRequest", "reversal"):
                    self.assertNotIn(forbidden, html)
                self.assertEqual(len({r["site"] for r in rows}), 12)
                self.assertEqual(Counter(r["expected"] for r in rows), {"A": 5, "B": 5, "INSUFFICIENT": 2})
                self.assertEqual(Counter(r["rule"] for r in rows), {"ALL": 4, "NORMAL": 4, "UNKNOWN": 4})
                for r in rows:
                    self.assertNotIn(r["call"], html)
                    assignments[r["site"], view, r["rule"]] += 1
        sites = {k[0] for k in assignments}
        self.assertEqual(assignments, dict.fromkeys(product(sites, VIEWS, ("ALL", "NORMAL", "UNKNOWN")), 1))

    def test_export_validation(self):
        with TemporaryDirectory() as work:
            path = Path(work) / "answers.json"
            name, _, rows = next(forms())
            record = dict(form=name, choices=[r["expected"] for r in rows], unclear=[False]*11 + [True])
            path.write_text(json.dumps(record))
            report = score_sheet(path)
            self.assertEqual(report["outcomes"], {"correct_choice": 10, "correct_abstention": 2})
            self.assertEqual(report["unclear_cases"], [12])
            for edit in ({"form": "absent"}, {"choices": ["A"]*11}, {"choices": ["C"]*12},
                         {"unclear": [0]*12}, {"name": "extra"}):
                path.write_text(json.dumps(record | edit))
                with self.assertRaises(ValueError):
                    score_sheet(path)
            path.write_text('{"form":"F01","form":"F02"}')
            with self.assertRaisesRegex(ValueError, "duplicate"):
                score_sheet(path)
