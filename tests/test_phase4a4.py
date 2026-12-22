"""Phase 4A.4 regression, including discriminating controls observed through public text."""

from collections import Counter
from html import unescape
from itertools import product
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from readiness_bench.artifacts import jsonl, json_bytes
from readiness_bench.phase4a3 import scoring
from readiness_bench.phase4a3.audit import index
from readiness_bench.phase4a3.evidence import parse
from readiness_bench.phase4a3.panel import resolve
from readiness_bench.phase4a4 import PLAN, PROOF, RISK, UNITS, VIEWS, audit, analysis, panel, rehearsal, review
from readiness_bench.phase4a4 import __main__ as cli
from tests.phase4a3_independent import read
from tests.phase4a3_review_audit import contract_count, plant_substitute
from tests.phase4a4_independent import check


class Phase4A4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files, cls.stop = cli.package()
        cls.rows = list(zip(*(map(json.loads, cls.files[n].splitlines())
                              for n in ("prompts.jsonl", "private/key.jsonl")), strict=True))
        cls.cells = index(cls.rows)
        cls.design = json.loads(cls.files["design.json"])
        cls.mock = json.loads(cls.files["rehearsal.json"])

    def cell(self, task, i, state, variant="core", view="L4", guide="goal"):
        return self.cells[task, i, state, view, guide, variant]

    def test_pins_and_stop(self):
        for name in cli.RECEIPTS:
            self.assertEqual(self.files[name+".json"], (PROOF/(name+".json")).read_bytes())
        self.assertEqual(self.stop["decision"], "hold_for_review_before_phase4b")
        self.assertEqual(self.stop["generation_budget"], 0)
        self.assertFalse(self.stop["inference_authorized"] or self.stop["confirmation_generated"])
        self.assertEqual(self.stop["business_recommendation"], "withheld")
        self.assertEqual(self.stop["human_review"], "pending")
        self.assertEqual(self.stop["model_calls"], 0)
        self.assertEqual((len(self.rows), panel.N_CORE, panel.N_MECHANISM), (28872, 9408, 10080))

    def test_public_boundary(self):
        self.assertEqual(len(set(m["prompt"] for m, k in self.rows)), 28872)
        for msg, k in self.rows:
            self.assertEqual(set(msg), {"id", "prompt"})
            self.assertNotIn(k["id"], msg["prompt"])
            self.assertNotRegex(msg["prompt"], r'(?i)expected(?! (?:net )?benefit)|"worlds"|correct answer|MOCK|source ticket')
        with self.assertRaises(ValueError):
            index(self.rows + [self.rows[0]])
        with self.assertRaises(ValueError):
            analysis.score(self.rows[1:], b"")

    def test_native_lengths(self):
        budget = json.loads(self.files["budget.json"])
        for config in ("4b", "14b", "gemma"):
            b = budget["models"][config]
            self.assertEqual(b["count"], len(self.rows))
            self.assertGreaterEqual(b["spare"], 266)
            for task in ("anchor", "allocation"):
                self.assertGreater(b["paired_deltas"][task+"/graph_minus_catalogue"][0], 0)
                self.assertLess(b["paired_deltas"][task+"/core_graph_minus_spaced"][1], 0)

    def test_balanced_actions_and_scored_mechanisms(self):
        for b in self.design["balance"].values():
            self.assertEqual(set(b["correct_slots"].values()), {48})
        for i, guide, v in product(UNITS, PLAN["guidance"], VIEWS):
            for task in ("anchor", "allocation"):
                for _, left, right in analysis.pairs(task):
                    for state, variant in (left, right):
                        _, k = self.cell(task, i, state, variant, v, guide)
                        self.assertTrue(k["family"] == "matched" or panel.mechanism(k))

    def test_authority_matches_original_shortcut_replay(self):
        wrong = Counter()
        for i, state, variant in product(UNITS, ("plant_all", "plant_normal"), audit.PLANT):
            msg, key = self.cell("anchor", i, state, variant)
            result, _, policy = plant_substitute(*read(msg["prompt"]))
            wrong["policy"] += policy != key["authority"]
            wrong["decision"] += result != key["expected"]
        self.assertEqual(wrong, {"decision": 96, "policy": 192})
        for block in self.design["authority"].values():
            self.assertEqual(block["plant_flip"], 48)
            self.assertEqual(block["plant_stable"], 48)
            self.assertEqual(block["vote_errors"], 48)

    def test_frequency_rotation_and_fallback(self):
        for b in self.design["authority"].values():
            for n in ("records_3", "records_4", "records_5", "minority", "majority", "tied"):
                self.assertEqual(b[n], 8)
            self.assertGreater(b["minority_core_errors"], 0)
            self.assertGreater(b["majority_core_errors"], 0)
        for i in UNITS:
            a, k = audit.at(self.cells, "anchor", i, "group_all")
            b, t = audit.at(self.cells, "anchor", i, "group_all", "published_late")
            self.assertNotEqual(k["worlds"][0]["basis"], t["worlds"][0]["basis"])
            self.assertEqual([r[3] for r in a["Revision"]], [r[3] for r in b["Revision"]])

    def test_nonisolated_edit_rejected(self):
        a, _ = audit.at(self.cells, "anchor", 7, "plant_all")
        b, _ = audit.at(self.cells, "anchor", 7, "plant_normal")
        with self.assertRaises(ValueError):
            audit.changed(a, dict(b, Revision=b["Revision"][::-1]), "Notice", "rule", 1)
        with self.assertRaises(ValueError):
            audit.changed(a, b, "Notice", "end", 1)

    def test_graph_adversaries_match_prior_procedure(self):
        errors = Counter()
        for i, state in product(UNITS, PLAN["allocation"]+PLAN["network_match"]):
            extra = state in PLAN["network_match"]
            m, k = self.cell("allocation", i, state, state if extra else "core", "L5")
            records, _ = read(m["prompt"])
            tables = parse(m["prompt"])[0]
            for gap in (False, True):
                predicted = contract_count(records, gap)
                self.assertEqual(audit.count_only(tables, gap), predicted)
                errors[extra, gap] += predicted != k["expected"]
        self.assertEqual(errors, {(False, False): 48, (False, True): 56, (True, False): 192, (True, True): 176})

    def test_equal_amounts_different_coverage(self):
        for i in UNITS:
            for a, b in (("unknown", "pending_other"), ("incomplete", "incomplete_other")):
                x, l = audit.at(self.cells, "allocation", i, a)
                y, r = audit.at(self.cells, "allocation", i, b, b)
                self.assertEqual(l["worlds"][0]["net"], r["worlds"][0]["net"])
                self.assertEqual((x["Contract"], x["Site"]), (y["Contract"], y["Site"]))
                self.assertEqual(l["expected"], "REVIEW")
                self.assertEqual(r["expected"], self.cell("allocation", i, "covered")[1]["expected"])

    def test_same_costs_deferral_or_inaction(self):
        for i in UNITS:
            high = self.cell("allocation", i, "pending_none", "pending_none")[1]
            self.assertEqual(len(high["worlds"]), 2)
            self.assertEqual(high["expected"], "NONE")
            self.assertEqual(self.cell("allocation", i, "unknown")[1]["expected"], "REVIEW")
            self.assertEqual(self.cell("allocation", i, "tie", "tie")[1]["expected"], "REVIEW")

    def test_controls_have_equal_denominators(self):
        self.assertEqual(self.design["common"], dict.fromkeys(RISK, 504))
        self.assertEqual(self.design["optional"]["L2"], {})
        self.assertEqual(self.design["optional"]["L4"], {"service": 1344, "packing": 96})
        self.assertEqual(self.design["optional"]["L5"], {"service": 1344, "packing": 48})
        for category in ("service", "packing", "presentation"):
            trial = self.mock["faults"][category]
            expected = "hold_common_control" if category == "presentation" else "inconclusive"
            self.assertEqual((trial["candidate"], trial["reference"]), (expected, expected))
            self.assertEqual(trial["paired_loss"], self.mock["idealised_delta"])
            if category != "presentation":
                self.assertGreater(trial["common_and_optional"]["L4"][category]["errors"], 0)

    def test_consistent_scoring_and_precision(self):
        detail, joint = self.mock["detail"], self.mock["joint"]
        self.assertEqual((detail["family"], len(detail["checks"])), (186, 186))
        self.assertEqual(detail["counts"], {"inconclusive": 186})
        self.assertEqual(joint["tally"], {"clears": 4, "inconclusive": 8})
        self.assertEqual(joint["deployment"], "withheld")
        self.assertEqual(joint["checks"]["anchor.deferral.candidate"]["units"], 41)
        self.assertEqual(joint["checks"]["allocation.deferral.candidate"]["units"], 48)
        for check in joint["checks"].values():
            self.assertAlmostEqual(check["upper"], 1 - .05**(1/check["units"]), 8)
            n = check["minimum_zero"]
            self.assertLess(1 - .05**(1/n), check["limit"])
            self.assertGreaterEqual(1 - .05**(1/(n-1)), check["limit"])

    def test_risk_faults_and_signs(self):
        f = self.mock["faults"]
        for name in ("repair", "coverage", "missing_deferral", "lost_slot"):
            self.assertEqual(f[name]["candidate"], "point_failure")
            self.assertEqual(f[name]["reference"], "point_failure")
            self.assertTrue(f[name]["detail_failures"])
        self.assertEqual(f["switch"]["path_pair"]["corners"], [1, 1, 0, 1])
        self.assertEqual(f["switch"]["path_pair"]["substitute_minus_reference_pp"], -100)
        self.assertIn("allocation.decidable.new_harm", f["switch"]["candidate_failures"])
        self.assertEqual(f["guidance"]["protocol"]["scheduled"]["interaction_pp"], 100)
        outages = f["outages"]
        for code in scoring.UNAVAILABLE:
            self.assertGreater(outages["tally"][code], 0)
        self.assertEqual(outages["protocol"]["scheduled"]["pairs"], 384)
        self.assertGreater(outages["protocol"]["completed"]["pairs"], outages["protocol"]["valid"]["pairs"])

    def test_one_outage_cannot_disappear_in_an_average(self):
        records = list(scoring.simulate(self.rows))
        i = next(i for i, (_, k) in enumerate(self.rows) if k["view"] == "L2" and k["guidance"] == "goal"
                 and k["state"] == "incomplete" and k["family"] == "matched")
        records[i]["response"] = "REVIEW or B"
        report = analysis.score(self.rows, jsonl(records))
        self.assertEqual(report.report["categories"]["invalid"], 1)
        units = analysis.unit_losses(report, "L2")["allocation", "deferral"]
        self.assertEqual(sum(units.values()), 1)
        self.assertEqual(len(units), 48)

    def test_mock_boundary_and_duplicate_outputs(self):
        record = {"id": self.rows[0][0]["id"], "response": "A"}
        for raw in (jsonl([record]), jsonl([dict(record, source="MOCK/oracle")]*2)):
            with self.assertRaises(ValueError):
                analysis.score(self.rows, raw)
        with self.assertRaises(ValueError):
            list(rehearsal.corrupt(self.rows, "unplanned"))

    def test_coordinator_and_reader_separation(self):
        forms = json.loads(self.files["private/readers.json"])
        ids = json.loads(self.files["private/pairs.json"])
        self.assertEqual(len(forms), 8)
        self.assertEqual(len(ids), 24)
        self.assertEqual(len(set(sum(ids, []))), 48)
        by_id = {m["id"]: (m, k) for m, k in self.rows}
        viewed = []
        for code, keys in forms.items():
            body = self.files["blind/"+code+".html"].decode()
            self.assertNotRegex(body, "Reveal|private/|<script|<mark>|https?://|MOCK")
            self.assertEqual(len({by_id[item["id"]][1]["site"] for item in keys}), 6)
            for prompt, answer in zip(re.findall(r"<pre>(.*?)</pre>", body, re.S), keys, strict=True):
                msg, k = by_id[answer["id"]]
                self.assertEqual(unescape(prompt), msg["prompt"])
                self.assertEqual(resolve(msg["prompt"])[3]["expected"], answer["expected"])
                self.assertNotIn(k["id"], body)
                viewed.append(k["id"])
        self.assertCountEqual(viewed, sum(ids, []))
        coordinator = self.files["private/inspect.html"].decode()
        self.assertEqual(coordinator.count("Reveal changes"), len(review.EXAMPLES))

    def test_exclusive_regeneration_and_independent_replay(self):
        with TemporaryDirectory() as tmp, patch.object(cli, "package", return_value=(self.files, self.stop)):
            folder = Path(tmp)/"run"
            cli.assess(folder, True)
            self.assertEqual(cli.assess(folder), self.stop)
            self.assertEqual(json_bytes(check(folder), pretty=True), (PROOF/"independent.json").read_bytes())
            with self.assertRaises(ValueError):
                cli.assess(folder, True)
            surprise = folder/"private"/"extra"
            surprise.write_bytes(b"")
            with self.assertRaises(ValueError):
                cli.assess(folder)
            surprise.unlink()
            path = folder/"decision.json"
            path.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                cli.assess(folder)
            path.unlink()
            path.symlink_to(folder/"manifest.json")
            with self.assertRaises(ValueError):
                cli.assess(folder)


if __name__ == "__main__":
    unittest.main()
