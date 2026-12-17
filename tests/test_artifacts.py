import csv
import hashlib
import json
import tempfile
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from readiness_bench.artifacts import generate, verify
from readiness_bench.generation import DESIGN, generate_sites
from readiness_bench.prompts import CONDITIONS, render
from readiness_bench.reference import ALL, EXCLUDE, Run


def read_records(path):
    return [json.loads(row) for row in path.read_bytes().splitlines()]


class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        generate(cls.root)
        cls.prompts = read_records(cls.root / "prompts.jsonl")
        cls.keys = verify(cls.root)
        cls.sites = generate_sites(DESIGN["seeds"]["pilot"])

    def test_schedule_and_separation(self):
        self.assertEqual(len(self.prompts), 240)
        self.assertEqual(len(self.keys), 240)
        self.assertEqual({row["id"] for row in self.prompts}, set(self.keys))
        self.assertEqual(len({row["prompt"] for row in self.prompts}), 240)
        self.assertNotEqual([r["id"] for r in self.prompts], list(self.keys))
        cells = defaultdict(set)
        for row in self.prompts:
            self.assertEqual(set(row), {"id", "prompt"})
            self.assertRegex(row["id"], r"^[a-f0-9]{32}$")
            self.assertNotIn(row["id"], row["prompt"])
            key = self.keys[row["id"]]
            cells[key.site].add((key.layout, key.supplied, key.guided))
        self.assertEqual(set(cells), set(range(1, 31)))
        self.assertTrue(all(c == set(CONDITIONS) for c in cells.values()))
        self.assertEqual(Counter(k.expected for k in self.keys.values()),
                         {"A": 80, "B": 80, "INSUFFICIENT": 80})

    def test_reconstruct_rows_and_decision_from_every_prompt(self):
        # Account for every line. An extra hint, rule, identifier or answer fails.
        for record in self.prompts:
            key = self.keys[record["id"]]
            parts = record["prompt"].splitlines()
            self.assertEqual(parts[:4], [
                "Which line has higher official energy intensity (total kWh divided by total kg of eligible runs)?",
                "The site either includes all runs or excludes changeovers. No other rules apply.",
                "If the supplied evidence does not determine a unique winner, return INSUFFICIENT.",
                "Return exactly one label from A, B, INSUFFICIENT.",
            ])
            parts = parts[4:]
            if key.guided:
                self.assertEqual(parts.pop(),
                    "For each rule consistent with the evidence, filter the runs, sum energy and "
                    "output separately for each line, divide the totals and compare the winners across rules.")
            rules = [ALL, EXCLUDE]
            if key.supplied:
                rules = [{"This site includes all runs.": ALL,
                          "This site excludes changeovers.": EXCLUDE}[parts.pop()]]
                self.assertEqual(rules[0], self.sites[key.site - 1].policy)
            if key.layout == "coded":
                self.assertEqual(parts.pop(0),
                    "MFG_LN_ID=line, OP_STS_CD=run type (N normal, C changeover), "
                    "MFG_OP_QTY_03=output (kg), UTL_NET_17=energy (kWh)")
                self.assertEqual(parts.pop(0), "MFG_LN_ID,OP_STS_CD,MFG_OP_QTY_03,UTL_NET_17")
                codes = {"N": "N", "C": "C"}
            else:
                self.assertEqual(parts.pop(0), "line,run type,output (kg),energy (kWh)")
                codes = {"normal": "N", "changeover": "C"}
            rows = tuple(Run(line, codes[t], int(q), int(e)) for line, t, q, e in csv.reader(parts))
            self.assertEqual(rows, self.sites[key.site - 1].runs)
            winners = set()
            for rule in rules:
                ratios = {}
                for line in ("A", "B"):
                    eligible = [r for r in rows if r.line == line and (rule == ALL or r.kind == "N")]
                    ratios[line] = Fraction(sum(r.kwh for r in eligible), sum(r.kg for r in eligible))
                self.assertNotEqual(ratios["A"], ratios["B"])
                winners.add(max(ratios, key=ratios.get))
            self.assertEqual(key.expected, winners.pop() if len(winners) == 1 else "INSUFFICIENT")

    def test_policy_removal_and_guidance_invariance(self):
        hints = set()
        for site in self.sites:
            for layout in ("coded", "descriptive"):
                for policy in (None, ALL, EXCLUDE):
                    plain = render(site.runs, layout, policy, False)
                    guided = render(site.runs, layout, policy, True)
                    body, hint = guided.rsplit("\n", 1)
                    self.assertEqual(plain, body)
                    hints.add(hint)
                    if policy is not None:
                        for guided_flag in (False, True):
                            visible = render(site.runs, layout, policy, guided_flag)
                            stripped = "\n".join(s for s in visible.splitlines()
                                                 if not s.startswith("This site "))
                            self.assertEqual(stripped, render(site.runs, layout, None, guided_flag))
        self.assertEqual(len(hints), 1)

    def test_regeneration_and_versioned_fingerprints(self):
        manifest = json.loads((self.root / "manifest.json").read_bytes())
        self.assertEqual(manifest["sha256"], {
            "prompts.jsonl": "418b28f829ae5db348c70470386b090c901ea7da26310647ad5ab74193cd0565",
            "private/answers.jsonl": "d2e7b02f3b8557b8bba40fe2c655092dd85a3e134724f99ae8ca69c5b0be6449",
            "private/sites.jsonl": "f4c4d5a0e272136d210ec42ba85b465a4a9ef58decb8446b525040a6406ca9d9",
            "private/diagnostics.json": "827467c6aa1bac4bf04c50cab6ed9e8e349cce9a76b84facd0765a829f2d8da9",
        })
        other = self.root.parent / "other"
        generate(other)
        for name, digest in manifest["sha256"].items():
            data = (other / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest)
            self.assertEqual((self.root / name).read_bytes(), data)
        self.assertEqual((self.root / "manifest.json").read_bytes(), (other / "manifest.json").read_bytes())
        for split, seed in (("development", None), ("custom", 137)):
            path = self.root.parent / split
            generate(path, split, seed)
            self.assertTrue(set(verify(path)).isdisjoint(self.keys))

    def test_tampering_and_overwrite_refused(self):
        other = self.root.parent / "changed"
        generate(other)
        for name in ("prompts.jsonl", "private/answers.jsonl", "private/sites.jsonl",
                     "private/diagnostics.json", "manifest.json"):
            file = other / name
            original = file.read_bytes()
            file.write_bytes(original + b" ")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                verify(other)
            with self.assertRaises(FileExistsError):
                generate(other)
            self.assertEqual(file.read_bytes(), original + b" ")
            file.write_bytes(original)

    def test_private_difficulty_and_length_checks(self):
        data = json.loads((self.root / "private/diagnostics.json").read_bytes())
        checks = data["assigned_policy_checks"]
        self.assertEqual(checks["all"]["unweighted_mean_agrees"], 26)
        self.assertEqual(checks["all"]["energy_total_agrees"], 23)
        for name, count in checks["all"].items():
            self.assertEqual(count, checks["stable"][name] + checks["reversal"][name])
        sizes = {(c["layout"], c["supplied"], c["guided"]): c["mean"]
                 for c in data["prompt_characters"]}
        self.assertEqual(set(sizes), set(CONDITIONS))
        for layout, supplied, guided in CONDITIONS:
            self.assertAlmostEqual(sizes[layout, supplied, True] - sizes[layout, supplied, False], 165)
            self.assertAlmostEqual(sizes["coded", supplied, guided] - sizes["descriptive", supplied, guided], 52)

    def test_duplicate_prompt_id_stops_generation(self):
        with patch("readiness_bench.artifacts.render", return_value="duplicated"):
            with self.assertRaisesRegex(ValueError, "duplicate request ID"):
                generate(self.root.parent / "duplicates")
