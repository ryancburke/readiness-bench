"""Independent checks for the successor grammar, calendar, authority and metric."""

import unittest
from dataclasses import replace

from readiness_bench.phase4a1.cases import BOUNDARIES, altered, boundary, expected, items
from readiness_bench.phase4a1.generate import STATES, VIEWS, project, sites
from readiness_bench.phase4a1.reference import check, from_db, from_records, resolve, solve, value
from readiness_bench.phase4a1.text import decode, prompt


class CaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites = sites()

    def test_independent_allocations_and_dates(self):
        changes = 0
        for site in self.sites:
            self.assertEqual(len({t.start for t in site.base.assignments}), 3)
            self.assertEqual(site.base.assignments[0], site.later[0])
            self.assertEqual(sum(a != b for a, b in zip(site.lines, site.delayed)), 1)
            for delayed, moves in ((False, site.base.assignments), (True, site.later)):
                joined = tuple(next(a.line for a in moves if a.meter == r.meter
                                    and r.day in range(a.start, a.end)) for r in site.base.runs)
                self.assertEqual(joined, site.delayed if delayed else site.lines)
                self.assertTrue(all(w.choice in "AB" for w in site.physical(delayed)))
            changes += site.physical()[0].choice != site.physical(True)[0].choice
        self.assertEqual(changes, 48)

    def test_authority_truth_including_disagreements(self):
        for site in self.sites:
            for state in STATES:
                facts = project(site, state)
                truth = check(facts)
                self.assertEqual(truth.authority, "PLANT_CONFLICT" if state.startswith("plant_conflict")
                                 else state.upper())
                self.assertEqual(truth.worlds, tuple(w for w in site.physical()
                                                     if len(truth.worlds) == 2 or state.endswith(w.rule.lower())))
                self.assertEqual(sum(n.rule == "ALL" for n in facts.notices), 3)
            g, h = [project(site, state) for state in STATES[:2]]
            self.assertNotEqual(g.parent, h.parent)
            self.assertEqual(replace(g, parent=h.parent), h)
            for active in (True, False):
                counts = [sum(n.scope == group and (n.start <= 20 < n.end) == active
                              for n in g.notices) for group in ("G1", "G2")]
                self.assertEqual(*counts)

    def test_catalogue_order_vs_changed_meaning(self):
        for site in self.sites[::7]:
            base = next(items(site))
            for view in VIEWS:
                order = altered(base, site, "catalogue")
                meaning = altered(base, site, "reinterpret")
                cases = [decode(prompt(c.data, view, c.display, c.reverse)) for c in (base, order, meaning)]
                a, b, c = cases
                self.assertEqual(a.parsed.facts, b.parsed.facts)
                self.assertNotEqual(a.reversed_rules, b.reversed_rules)
                self.assertEqual(solve(a), solve(b))
                self.assertEqual(solve(c), site.physical()[1].choice)
                self.assertEqual(a.parsed.names, c.parsed.names[::-1])
                self.assertEqual(a.parsed.facts.runs, c.parsed.facts.runs)
                self.assertNotEqual(a.parsed.facts.notices, c.parsed.facts.notices)

    def test_edge_and_hand_cases(self):
        for i, (_, _, hand) in enumerate(BOUNDARIES):
            case = boundary(self.sites[i], i)
            result = from_records(case.data)
            self.assertEqual(result, from_db(case.data))
            self.assertEqual(value("threshold", result), hand)
            self.assertEqual(expected(case), hand)
            if hand.endswith(("TIE", "UNDEFINED")):
                with self.assertRaises(ValueError):
                    value("action", result)
            for view in VIEWS:
                question = prompt(case.data, view, case.display, case.reverse, case.task)
                self.assertEqual(resolve(question)["answer"], hand)

    def test_rounding_does_not_change_ground_truth(self):
        def probe(i):
            return check(boundary(self.sites[i], i).data)
        self.assertEqual(value("metric", probe(4)), [4000, 4001, 4001, 4000, 1000, 1000])
        self.assertEqual(value("threshold", probe(4)), "BELOW ABOVE B")
        self.assertEqual(value("metric", probe(5))[-2:], [503, 503])
        self.assertEqual(value("metric", probe(9)), [0, 0, 0, 0, None, None])

    def test_damaged_records_are_errors(self):
        data = self.sites[0].base
        moves = tuple(a._replace(end=19) if a.end == 21 else a for a in data.assignments)
        for damaged in (replace(data, parent="G9"), replace(data, assignments=moves),
                        replace(data, runs=(data.runs[0],)*6),
                        replace(data, runs=(data.runs[0]._replace(kg=0),))):
            for evaluator in (from_db, from_records):
                with self.assertRaises(ValueError):
                    evaluator(damaged)
        text = prompt(data, "L5", self.sites[0].style, False, "authority")
        for changed in (text.replace("type Meter", "type Line"), text.replace("production+", "other+"),
                        text.replace("reportDay 20", "reportDay 21"), text+"\nAnswer A"):
            with self.assertRaises(ValueError):
                resolve(changed)
