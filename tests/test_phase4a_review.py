"""Synthetic exports check the worksheet boundary and coordinator tooling only."""

import json
import re
import unittest
from collections import Counter
from html import unescape
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.phase4a import inspect, review
from readiness_bench.phase4a.budget import EVIDENCE
from readiness_bench.phase4a.panel import VIEWS, load_panel, verify


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.root = cls.folder / "development"
        verify(cls.root, create=True)
        cls.panel = load_panel(cls.root)
        cls.forms = list(review.rotations(cls.panel))
        cls.sheets = cls.folder / "forms"
        cls.manifest = review.generate(cls.root, cls.sheets)

    def test_blind_forms(self):
        self.assertEqual(self.manifest, json.loads((EVIDENCE/"forms.json").read_bytes()))
        self.assertEqual(len(list(self.sheets.iterdir())), 16)
        counts = Counter()
        for codes, cases in self.forms:
            self.assertEqual(len({k["site"] for _, k in cases}), 7)
            self.assertEqual({k["view"] for _, k in cases}, set(VIEWS))
            for _, k in cases:
                counts[k["view"], k["site"], k["state"], k["guidance"]] += 1
            copies = []
            for code in codes:
                text = (self.sheets / f"review-{code}.html").read_text()
                self.assertEqual(text.count("<section hidden>"), 7)
                self.assertIn("default-src 'none'", text)
                self.assertNotRegex(text, r"phase4a|Readiness Bench|Qwen|Gemma|expected|inventory|https?:|fetch\(|localStorage")
                self.assertNotRegex(text, r"\b(?:L[0-5]|EDGE|reversal|stable)\b")
                snippets = [unescape(p) for p in re.findall(r"<pre>(.*?)</pre>", text, flags=re.S)]
                for i, (snippet, (msg, key)) in enumerate(zip(snippets, cases, strict=True)):
                    self.assertNotIn(msg["id"], text)
                    self.assertEqual(snippet, msg["prompt"].rsplit("\n", 1)[0])
                    options = re.findall(f'name="q{i}" value="(.*?)"', text)
                    self.assertEqual("".join(a[0] for a in options), key["order"]+"S")
                copies.append(text.replace(code, "SLOT"))
            self.assertEqual(*copies)
        self.assertEqual(counts, {(view, *case): 1 for view, case in product(VIEWS, review.CASES)})
        with self.assertRaises(FileExistsError):
            review.generate(self.root, self.sheets)

    def test_complete_and_partial_returns(self):
        paths = []
        for codes, cases in self.forms:
            for code in codes:
                path = self.folder / (code+".json")
                path.write_text(json.dumps(dict(form=code, choices=[k["expected"] for _, k in cases],
                                                flags=["clear"]*7)))
                paths.append(path)
        result = review.evaluate(self.root, paths)
        self.assertEqual(result["complete_pairs"], 8)
        self.assertEqual(result["comparable_items"], 56)
        self.assertFalse(result["items_to_review"])
        self.assertFalse(result["inference_authorized"])
        record = json.loads(paths[0].read_text())
        record["choices"][0] = "SKIP"
        record["choices"][1] = "A" if record["choices"][1] != "A" else "B"
        record["flags"][2] = "policy"
        paths[0].write_text(json.dumps(record))
        result = review.evaluate(self.root, paths[:2])
        self.assertEqual(result["outcomes"]["skipped"], 1)
        self.assertEqual(result["comparable_items"], 6)
        self.assertEqual(result["disagreements"], 1)
        self.assertEqual(len(result["missing"]), 14)
        self.assertEqual(len(result["items_to_review"]), 3)
        with self.assertRaises(ValueError):
            review.evaluate(self.root, paths + [paths[0]])

    def test_malformed_and_foreign_exports(self):
        path = self.folder / "invalid.json"
        record = dict(form=self.forms[0][0][0], choices=["B"]*7, flags=["clear"]*7)
        for edit in (dict(form="foreign"), dict(choices=["A"]*6), dict(flags=[False]*7),
                     dict(choices=["B."]*7), dict(name="unrequested")):
            path.write_text(json.dumps(record | edit))
            with self.assertRaises(ValueError):
                review.evaluate(self.root, [path])
        path.write_text('{"form":"test",' + json.dumps(record)[1:])
        with self.assertRaises(ValueError):
            review.evaluate(self.root, [path])

    def test_inspection_is_private_and_byte_faithful(self):
        page = self.folder / "private.html"
        summary = inspect.assemble(self.root, page)
        self.assertTrue(summary["contains_answers"])
        text = page.read_text()
        self.assertIn("Contains answer keys", text)
        self.assertIn("default-src 'none'", text)
        payload = json.loads(text.split('id="cases">')[1].split('</script>')[0])
        count = 0
        for p, k in self.panel:
            if k["site"] in inspect.EXAMPLES and k["variant"] == "base":
                case = payload[f'{k["site"]}/{k["state"]}/{k["guidance"]}']
                self.assertEqual(case["expected"], k["expected"])
                self.assertEqual(case["views"][k["view"]]["prompt"], p["prompt"])
                count += 1
        self.assertEqual(count, 224)
        with self.assertRaises(FileExistsError):
            inspect.assemble(self.root, page)
