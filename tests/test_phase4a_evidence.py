"""Independent hand cases and adverse changes to model-visible evidence. No inference."""

import unittest
from dataclasses import replace
from itertools import product

from readiness_bench.phase4a.domain import World
from readiness_bench.phase4a.evaluate import fractions, sql
from readiness_bench.phase4a.generate import PLAN
from readiness_bench.phase4a.reader import read
from readiness_bench.phase4a.render import Display, render
from readiness_bench.phase4a.witnesses import examples, verify_examples


class VisibleEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.cases = {name: facts for name, facts, _ in examples()}
        self.raw = self.cases["inherited"]
        self.prompts = {v: render(self.raw, v, Display("ABI")) for v in PLAN["views"]}

    def test_exact_hand_totals_and_edges_that_matter(self):
        self.assertEqual(len(verify_examples()), 12)
        for evaluator in (fractions, sql):
            unknown = evaluator(self.cases["remove_decisive_notice"])
            self.assertEqual(unknown.answer, "INSUFFICIENT")
            self.assertEqual(unknown.worlds, (World("ALL", 150, 300, 150, 165, "A"),
                                              World("NORMAL", 100, 100, 100, 150, "B")))
            self.assertEqual(evaluator(self.cases["stable_unknown"]).answer, "B")
            self.assertEqual(evaluator(self.cases["stable_unknown"], lower=True).answer, "A")
            self.assertEqual(evaluator(self.cases["same_priority_conflict"], lower=True).answer, "INSUFFICIENT")
            self.assertEqual(evaluator(self.cases["duplicate_agreement"]).worlds, unknown.worlds[1:])

    def test_parser_needs_only_text(self):
        for view, lower, style in product(PLAN["views"], (True, False), (True, False)):
            spec = Display("IBA", steps=True, lower=lower, names=("BLUE", "RED"), energy_first=style,
                           swap_status=style, swap_codes=not style)
            case = read(render(self.raw, view, spec))
            self.assertEqual(case.facts, self.raw)
            self.assertEqual((case.steps, case.order, case.names, case.view), (True, "IBA", spec.names, view))
            self.assertEqual(sql(case.facts, case.lower).answer, "B" if lower else "A")
        self.assertEqual(read(self.prompts["EDGE"]).triples, read(self.prompts["L5"]).triples)

    def test_decisive_visible_mutations_change_answer(self):
        for level in PLAN["views"]:
            text = self.prompts[level]
            old = "parent G1" if level in ("EDGE", "L5") else "P1 G1 20"
            self.assertIn(old, text)
            changed = read(text.replace(old, old.replace("G1", "G2")))
            self.assertEqual(sql(changed.facts).answer, "B")
            self.assertEqual(fractions(changed.facts).answer, "B")
        opaque = self.prompts["L0"]
        # The reader must follow the actual codebook, including when reversed in isolation.
        inverted = opaque.replace("=output_kg", "=TMP").replace("=energy_kWh", "=output_kg").replace("=TMP", "=energy_kWh")
        self.assertEqual(fractions(read(inverted).facts).answer, "B")
        self.assertNotEqual(read(inverted).facts, self.raw)

    def test_fail_closed_on_damaged_or_leaking_cases(self):
        for v, before, after in (
            ("L0", "P=production", "P=changeover"), ("L0", "Q=changeover", "P=changeover"),
            ("L1", "R2 M8", "R1 M8"), ("L2", "integer kg sum", "integer g sum"),
            ("L3", "T3 M8 A 11", "T3 M8 A 10"), ("L3", "T3 M8 A 11", "T3 M8 A 12"),
            ("L4", "plant before parent", "parent before plant"), ("L4", "NORMAL | production", "ALL | production"),
            ("L5", "R1 -> type Run", "R1 -> type Run | line A"),
            ("L5", "parent G1", "parent G3"), ("L5", "meter M7", "meter M9"),
            ("L5", "source MES", "source Registry"), ("EDGE", "M7 type Meter\n", ""),
            ("EDGE", "A plant P1", "A plant P1\nA plant P1"), ("EDGE", "I1 formula", "I1 winner"),
            ("EDGE", "N1 rule ALL", "N1 rule G1"), ("EDGE", "P1 parent G1", "G1 parent P1"),
        ):
            with self.subTest(view=v, edit=before):
                self.assertIn(before, self.prompts[v])
                with self.assertRaises(ValueError):
                    read(self.prompts[v].replace(before, after, 1))
        for prompt in self.prompts.values():
            with self.assertRaises(ValueError):
                read(prompt + "\nCorrect answer A")

    def test_ties_empty_denominators_and_damaged_events_are_not_missing_policy(self):
        for evaluator in (sql, fractions):
            for rows in (self.raw.runs[:1], tuple(r._replace(kwh=r.kg) for r in self.raw.runs),
                         (self.raw.runs[0]._replace(kg=0), *self.raw.runs[1:])):
                case = replace(self.raw, runs=rows)
                with self.assertRaises(ValueError):
                    evaluator(case)
