"""Offline review fixtures and adversarial checks. No inference and no human observations."""

import json
from pathlib import Path
import tempfile
import unittest

from readiness_bench.artifacts import json_bytes, jsonl
from readiness_bench.phase4a2 import PLAN, PROOF, VIEWS, analysis, audit, decision, panel, review
from readiness_bench.phase4a2.__main__ import match
from readiness_bench.phase4a2.services import resolve
from readiness_bench.phase4a2.text import parse


class DesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.files, cls.manifest = panel.compile_panel()
        cls.idx = audit.index(cls.rows)

    def test_receipts_and_public_boundary(self):
        match("manifest", self.manifest)
        self.assertEqual(self.manifest["previous"]["disposition"], "closed_development_only")
        self.assertFalse(PLAN["confirmation_generated"])
        self.assertEqual(0, PLAN["generation_budget"])
        for public, key in self.rows:
            self.assertEqual(set(public), {"id", "prompt"})
            self.assertEqual(public["id"], key["id"])
            self.assertNotIn(key["id"], public["prompt"])
            self.assertNotIn("phase4a2", public["prompt"])
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            with self.assertRaises(FileExistsError):
                panel.materialize(root, create=True)
            (root/"prompts.jsonl").write_bytes(self.files["prompts.jsonl"]+b"\n")
            with self.assertRaisesRegex(ValueError, "unverified"):
                panel.materialize(root)

    def test_balanced_guidance_and_native_counts(self):
        report = audit.design(self.rows)
        match("audit", report)
        measured = audit.budget(self.rows)
        match("budget", measured)
        self.assertEqual(sum(r["inputs"] for r in measured["models"].values()), 19632)
        with self.assertRaises(ValueError):
            audit.design(self.rows[:-1]+self.rows[:1])
        with self.assertRaises(ValueError):
            audit.budget(self.rows[::-1])

    def test_all_plant_overrides_of_disputed_parents(self):
        for view in VIEWS:
            for site in range(1, 49):
                group, a, b = [self.idx[site, state, view, "goal", "core"] for state in
                               ("group_conflict", "plant_all", "plant_normal")]
                self.assertEqual(group[1]["worlds"], a[1]["worlds"]+b[1]["worlds"])
                self.assertEqual(group[1]["expected"] == "INSUFFICIENT",
                                 a[1]["expected"] != b[1]["expected"])
                for text, key in (a, b):
                    f = parse(text)[0].parsed.facts
                    active = [n for n in f.notices if n.start <= f.report < n.end]
                    self.assertEqual({n.rule for n in active if n.scope == f.parent}, {"NORMAL", "ALL"})
                    self.assertEqual(sum(n.scope == "P1" for n in active), 1)
                    self.assertEqual(key["authority"], key["state"].upper())

    def test_membership_is_required_and_no_materialized_parent(self):
        for view in VIEWS:
            left, right = [self.idx[35, "group_all", view, "goal", variant] for variant in ("core", "membership")]
            self.assertEqual([x[1]["expected"] for x in (left, right)], ["A", "B"])
            case, h, _, edges = parse(left[0])
            self.assertFalse(any(t[:2] == ("P1", "parent") for t in edges))
            self.assertEqual(h.parent(case.parsed.facts.report), case.parsed.facts.parent)
            with self.assertRaises(ValueError):
                parse(left[0].replace("H1 ", "H2 ", 1))
        a, b = [parse(self.idx[35, "plant_all", v, "goal", "core"][0])[-1] for v in ("L5", "EDGE")]
        self.assertEqual(a, b)
        self.assertEqual(sum(p == "type" and o == "Membership" for s, p, o in a), 2)
        text = self.idx[35, "group_all", "L5", "goal", "core"][0]
        with self.assertRaises(ValueError):
            parse(text.replace("EnergyOffice", "Elsewhere"))

    def test_repair_uses_both_resolutions_and_no_hidden_choice(self):
        deferred = 0
        for site in range(1, 49):
            pending, east, west = [self.idx[site, "group_all", "L4", "goal", name]
                                   for name in ("pending", "east", "west")]
            answers = [resolve(text)["expected"] for text, _ in (pending, east, west)]
            self.assertEqual(answers[0], answers[1] if answers[1] == answers[2] else "INSUFFICIENT")
            deferred += answers[0] == "INSUFFICIENT"
            self.assertEqual(pending[0].replace("verification pending", "verification west"), west[0])
            self.assertEqual(pending[1]["worlds"], east[1]["worlds"]+west[1]["worlds"])
        self.assertEqual(deferred, 29)
        with self.assertRaises(ValueError):
            resolve(pending[0].replace("verification pending", "verification both"))

    def test_service_is_auditable_and_probes_are_conditional(self):
        for name in ("join", "totals"):
            text, key = self.idx[7, "group_conflict", "L4", "goal", name]
            self.assertEqual(resolve(text)["expected"], "INSUFFICIENT")
            with self.assertRaisesRegex(ValueError, "service assertion"):
                resolve(text.replace("R1=", "R1=X"))
            for rule, w in zip(("ALL", "NORMAL"), key["worlds"], strict=True):
                text, probe = self.idx[7, "group_conflict", "L4", "goal", rule]
                self.assertEqual(resolve(text)["worlds"], [w])
                self.assertEqual(probe["authority"], "ASSUMED_"+rule)

    def test_simulations_protect_scope_and_failure_denominators(self):
        result = analysis.rehearse(self.rows)
        match("mock", result)
        mixed = result["injected"]["mixed"]
        self.assertEqual(sum(sum(row.values()) for row in mixed["by_family"].values()), 6544)
        self.assertLess(mixed["received"], mixed["scheduled"])
        self.assertEqual(result["injected"]["reinterpret"]["by_variant"]["reinterpret"]["wrong_choice"], 112)
        self.assertEqual(result["injected"]["none"]["all_scheduled_correct_factories"], 48)
        self.assertEqual(result["injected_guidance_vs_oracle"]["pooled"]["all_scheduled"]["paired_cells"], 384)

    def test_sensitivity_and_mock_only_boundary(self):
        ident = self.rows[0][1]["id"]
        row = dict(id=ident, response="A", source="MOCK/always-a")
        partial = analysis.Scores(self.rows, jsonl([row]))
        stats, _ = analysis.primary(partial, partial, sorted(partial.sites), analysis.INVALID)
        self.assertIsNone(stats["interaction_pp"])
        self.assertEqual(stats["paired_cells"], 0)
        for data in ([row, row], [dict(row, id="unknown")], [dict(row, source="RECORDED")]):
            with self.assertRaises(ValueError):
                analysis.Scores(self.rows, jsonl(data))

    def test_risk_limits_and_costs_are_only_hypotheses(self):
        plan = decision.planning(self.rows)
        match("planning", plan)
        self.assertEqual(plan["perfect_software"]["statistical_screen"], "inconclusive")
        self.assertGreater(plan["zero_event_upper"]["24"], .23)
        self.assertEqual(plan["never_defer_vs_oracle"]["statistical_screen"], "point_failure")
        self.assertAlmostEqual(decision.overhead("candidate", 5000), decision.overhead("reference", 5000))
        self.assertEqual(plan["perfect_software"]["cost_scenarios"]["base"]["candidate"]["expected_loss"], .25)
        with self.assertRaises(ValueError):
            decision.loss({}, mix={"supplied": 1.5, "stable": -.5, "ambiguous": 0})

    def test_review_is_disjoint_and_keeps_skips_and_unavailable_readers(self):
        self.assertEqual(review.review([])["returned_forms"], 0)
        review_rows, _ = review.clarity(None)
        self.assertTrue({m["id"] for m, k in review_rows}.isdisjoint(m["id"] for m, k in self.rows))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            match("inspection", review.inspect(self.rows, root/"private.html"))
            forms = review.worksheets(root/"blind")
            match("forms", forms)
            for path in (root/"blind").iterdir():
                html = path.read_text()
                self.assertFalse(any(marker in html for marker in ("expected", "phase4a2", "PLANT_ALL", "Qwen")))
                self.assertEqual(html.count("<section hidden>"), 7)
            paths = []
            for name in forms["pairs"][0]:
                code = name[7:-5]
                path = root/(code+".json")
                path.write_bytes(json_bytes(dict(form=code, choices=["SKIP"]*7, flags=["fields"]*7)))
                paths.append(path)
            report = review.review(paths)
            self.assertEqual(report["outcomes"], {"skipped": 14})
            self.assertEqual(len(report["missing"]), 12)
            self.assertEqual(report["complete_pairs"], 1)
            self.assertFalse(report["inference_authorized"])
            with self.assertRaises(ValueError):
                review.review([paths[0], paths[0]])
            paths[0].write_text(json.dumps({"form": code, "choices": [], "flags": []}))
            with self.assertRaises(ValueError):
                review.review(paths[:1])
