"""Reproducibility, information boundaries and negative controls for Phase 4A."""

import json
import unittest
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.phase4a.budget import EVIDENCE, report
from readiness_bench.phase4a.domain import FLIP, LINES
from readiness_bench.phase4a.generate import ORDERS, PLAN, factories, project
from readiness_bench.phase4a.panel import PRIVATE, PUBLIC, VIEWS, load_panel, verify
from readiness_bench.phase4a.reader import read
from readiness_bench.phase4a.render import Display, render


class DevelopmentPanel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "development"
        cls.manifest = verify(cls.root, create=True)
        cls.panel = load_panel(cls.root)

    def test_schedule_and_separation(self):
        self.assertEqual(self.manifest, json.loads((EVIDENCE/"manifest.json").read_bytes()))
        self.assertEqual(self.manifest["design"]["generation_budget"], 0)
        self.assertEqual(len(self.panel), 8064)
        self.assertEqual(len({p["prompt"] for p, _ in self.panel}), 8064)
        self.assertEqual(sum(len(k["worlds"]) for _, k in self.panel), 12096)
        signatures, edges = defaultdict(set), defaultdict(dict)
        for p, k in self.panel:
            self.assertEqual(set(p), {"id", "prompt"})
            self.assertEqual(p["id"], k["id"])
            self.assertRegex(p["id"], r"^[0-9a-f]{32}$")
            self.assertNotRegex(p["prompt"], r"INSUFFICIENT is correct|[0-9a-f]{32}|phase4a|ground.truth|expected")
            group = k["site"], k["state"], k["variant"]
            signatures[group].add((k["expected"], k["inventory"]))
            if k["view"] in ("EDGE", "L5"):
                edges[group, k["guidance"]][k["view"]] = read(p["prompt"]).triples
        self.assertEqual(len(edges), 1152)
        self.assertTrue(all(v["EDGE"] == v["L5"] for v in edges.values()))
        self.assertTrue(all(len(v) == 1 for v in signatures.values()))

    def test_joint_balance_and_control_keys(self):
        source = {(k["site"], k["state"], k["view"]): (p, k) for p, k in self.panel
                  if k["variant"] == "base" and k["guidance"] == "goal"}
        for view in VIEWS:
            counts = Counter()
            for i in range(1, 97):
                items = [source[i, state, view] for state in PLAN["states"]]
                choices = [k["expected"] for _, k in items]
                a, n, u, c = choices
                self.assertEqual(u, a if a == n else "INSUFFICIENT")
                self.assertEqual(c, u)
                self.assertEqual([len(k["worlds"]) for _, k in items], [1, 1, 2, 2])
                first = read(items[0][0]["prompt"]).facts.assignments[0].line
                counts[items[0][1]["order"], a, n, first, items[0][1]["path"]] += 1
            self.assertEqual(counts, dict.fromkeys(product(ORDERS, LINES, LINES, LINES, ("direct", "inherited")), 1))
        for p, key in self.panel:
            alt = key["variant"]
            other, base = source[key["site"], key["state"], key["view"]]
            expected = FLIP[base["expected"]] if alt in ("entity", "lower") else base["expected"]
            self.assertEqual(expected, key["expected"])
            if alt != "entity":
                self.assertEqual(base["inventory"], key["inventory"])
            if alt in ("options", "lower") or key["guidance"] == "steps":
                a, b = p["prompt"].splitlines(), other["prompt"].splitlines()
                changed = [i for i, pair in enumerate(zip(a, b, strict=True)) if pair[0] != pair[1]]
                target = {"options": len(a)-1, "lower": 0, "base": 2}[alt]
                self.assertEqual(changed, [target])

    def test_hidden_assignment_cannot_change_public_text(self):
        for factory in factories():
            for kind in ("hidden", "conflict"):
                left, right = [project(factory, policy, **{kind: True}) for policy in ("ALL", "NORMAL")]
                for view in VIEWS:
                    style = Display(factory.order)
                    self.assertEqual(render(left, view, style), render(right, view, style))
            known = [project(factory, policy) for policy in ("ALL", "NORMAL")]
            self.assertNotEqual(*known)
            for x, y in zip(*(data.notices for data in known), strict=True):
                self.assertEqual(x._replace(scope=y.scope), y)
            for variant in [left, right, *known]:
                self.assertEqual(Counter(n.rule for n in variant.notices), {"ALL": 3, "NORMAL": 3})

    def test_conflict_shortcut_removed_from_every_base_view(self):
        counts = defaultdict(Counter)
        old_strategy = Counter()
        for msg, key in self.panel:
            if key["variant"] != "base" or key["state"] not in ("CONFLICT", "UNKNOWN"):
                continue
            visible = read(msg["prompt"])
            data = visible.facts
            direct = any(n.scope == "P1" and n.start <= data.report < n.end for n in data.notices)
            first = data.assignments[0].line
            signature = visible.view, visible.steps, key["state"], visible.order, first, direct
            counts[signature][key["expected"]] += 1
            if key["state"] == "CONFLICT":
                guess = direct ^ (first == "A") ^ (visible.order in ("AIB", "IAB", "IBA"))
                old_strategy[key["site"] <= 48] += int(guess == (key["expected"] != "INSUFFICIENT"))
        self.assertEqual(len(counts), (12+24)*2*7)
        for group in counts.values():
            self.assertEqual(group["A"], group["B"])
            self.assertEqual(group["INSUFFICIENT"], 2*group["A"])
        self.assertEqual(old_strategy[True], 48*2*7)
        self.assertEqual(old_strategy[False], 0)

    def test_native_lengths_and_negative_controls(self):
        actual = report(self.root)
        self.assertEqual(actual, json.loads((EVIDENCE/"budget.json").read_bytes()))
        self.assertEqual(set(actual["models"]), {"4b", "14b", "gemma"})
        for data in actual["models"].values():
            self.assertEqual(data["count"], 8064)
            self.assertGreater(data["margin"], 0)
            for factor in ("guidance", *PLAN["alternates"], "UNKNOWN-ALL", "NORMAL-ALL", "CONFLICT-ALL"):
                d = data["differences"][factor]
                self.assertEqual(d["equal"], d["n"])
            self.assertGreater(data["differences"]["L5-L4"]["min"], 400)
        for proxies in self.manifest["development"]["supplied_correct_of_96"].values():
            self.assertEqual(proxies["mean_of_ratios"], 48)
            self.assertEqual(proxies["first_assignment"], 48)
            self.assertEqual(proxies["smallest_kg"], 56)
        with self.assertRaises(ValueError):
            report(self.root, self.root / "manifest.json")

    def test_tamper_and_create_once(self):
        with self.assertRaises(FileExistsError):
            verify(self.root, create=True)
        for name in (PUBLIC, PRIVATE, "private/inventory.jsonl", "private/source.jsonl", "manifest.json"):
            file = self.root / name
            original = file.read_bytes()
            try:
                file.write_bytes(original + b"\n")
                with self.assertRaises(ValueError):
                    load_panel(self.root)
            finally:
                file.write_bytes(original)
