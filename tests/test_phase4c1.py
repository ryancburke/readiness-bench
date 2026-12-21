"""Offline regression and anti-selection checks for the 4C.1 amendment."""

from collections import Counter, defaultdict
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from readiness_bench.artifacts import json_bytes
from readiness_bench.phase4c1 import MODELS, PLAN, PROOF, TASKS, VIEWS, WORDS, frozen
from readiness_bench.phase4c1.__main__ import assess
from readiness_bench.phase4c1.analysis import Mock, draws, estimate, grade, implied, rehearse, score
from readiness_bench.phase4c1.audit import budget, design
from readiness_bench.phase4c1.layout import presentations
from readiness_bench.phase4c1.panel import PUBLIC, schedule
from readiness_bench.phase4c1.sample import draw, frame, layout
from tests.phase4c1_independent import recount


class Amendment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        cls.decision = assess(cls.root, create=True)
        cls.rows = schedule()

    def test_roster_hold_and_provenance(self):
        frozen()
        self.assertCountEqual(MODELS, ("4b","9b","14b","gemma"))
        self.assertEqual(self.decision["generation_budget"], 0)
        self.assertFalse(self.decision["inference_authorized"])
        self.assertIsNone(self.decision["capability_order"])
        self.assertEqual(self.decision["human_review"], "pending")
        self.assertEqual(self.decision["previous_pair"], "failed_hold")
        self.assertEqual(PLAN["models"]["14b"]["role"], "retired_primary_diagnostic")
        self.assertEqual(PLAN["models"]["4b"]["role"], "historical_baseline")
        self.assertEqual(self.decision, assess(self.root))

    def test_one_draw_all_partitions_and_no_repeat(self):
        d = draw()
        self.assertEqual(d["column"], 3)
        self.assertEqual(d["selected"]["anchor"], [6,7,15,17,20,21,25,30,31,33,39,44])
        self.assertEqual(d["selected"]["allocation"], [1,3,18,20,22,24,30,32,33,40,43,46])
        for task in TASKS:
            all_ids = []
            for block, groups in d["partitions"][task].items():
                self.assertEqual(len(groups), 4)
                for ids in groups:
                    self.assertEqual(len(ids), 6)
                    all_ids.extend(ids)
                    rows = [frame()[task,i] for i in ids]
                    self.assertTrue(all(x["block"] == block for x in rows))
                    if task == "anchor":
                        self.assertEqual(sum(x["pair"][0] != x["pair"][1] for x in rows), 3)
                        self.assertEqual(Counter(x["basis"] for x in rows), {"gross":3, "net":3})
                        for j in (0,1):
                            self.assertIn(sum(x["gaps"][j] == "near" for x in rows), [2,3,4])
                    else:
                        self.assertEqual(Counter(x["high"] for x in rows), {"A":3, "B":3})
                        self.assertEqual(Counter(x["band"] for x in rows), {"edge":1,"small":2,"wide":3})
            self.assertCountEqual(all_ids, range(1,49))
        for column in range(4):
            self.assertEqual(Counter(frame()["anchor",i]["pair"]
                                     for groups in d["partitions"]["anchor"].values() for i in groups[column]),
                             {"AA":3,"AB":3,"BA":3,"BB":3})

    def test_first_site_correction_preserves_draw_and_options(self):
        now = presentations()
        self.assertEqual(layout("anchor"), now["anchor"])
        for i, original in layout("allocation").items():
            self.assertEqual(original | {"reverse":now["allocation"][i]["reverse"]}, now["allocation"][i])
        audit = design(self.rows)["allocation_first_site"]
        self.assertEqual(audit["changed_sites"], [1,3,20,24])
        for state in ("covered","backup"):
            self.assertEqual([sum(b[state][v] for b in audit["by_block"].values())
                              for v in ("locked","revised")], [10,6])

    def test_exact_panels_wordings_and_references(self):
        self.assertEqual(json_bytes(recount(self.root),pretty=True), (PROOF/"independent.json").read_bytes())
        self.assertEqual([p.name for p in (self.root/"public").iterdir()], ["prompts.jsonl"])
        self.assertEqual(budget(self.rows)["public_sha256"], recount(self.root)["public_sha256"])
        self.assertEqual(self.decision["max_input"], 998)
        seen = defaultdict(set)
        for msg, k in self.rows:
            self.assertEqual(set(msg), {"id","prompt"})
            if k["kind"] == "direct":
                self.assertNotIn("Computed records", msg["prompt"])
                self.assertNotIn("Records Catalogue", msg["prompt"])
                seen[k["task"],k["site"],k["state"]].add((k["view"],k["wording"]))
        self.assertEqual(len(seen), 168)
        self.assertTrue(all(group == set(product(VIEWS, WORDS)) for group in seen.values()))

    def test_reject_condition_loss_and_drift(self):
        with self.assertRaises(ValueError):
            design(self.rows[:-1])
        with self.assertRaises(ValueError):
            design(self.rows + self.rows[:1])
        duplicate = deepcopy(self.rows)
        duplicate[0][0]["answer"] = "A"
        with self.assertRaises(ValueError):
            design(duplicate)
        with self.assertRaises(ValueError):
            budget(self.rows[::-1])
        with self.assertRaises(ValueError):
            assess(self.root, create=True)

    def test_reader_rotations_and_disjointness(self):
        keys = json.loads((self.root/"private/readers.json").read_bytes())
        self.assertEqual(len(keys), 48)
        grid = defaultdict(set)
        for k in keys:
            self.assertNotIn(k["site"], draw()["selected"][k["task"]])
            grid[k["task"], k["site"]].add((k["view"], k["wording"]))
        self.assertEqual(len(grid), 12)
        self.assertTrue(all(x == set(product(VIEWS, WORDS)) for x in grid.values()))
        for form in range(1,5):
            subset = [k for k in keys if k["form"] == form]
            self.assertEqual(len(set((k["task"],k["site"]) for k in subset)),12)
            self.assertEqual(Counter((k["view"],k["wording"]) for k in subset),
                             dict.fromkeys(product(VIEWS,WORDS),3))
            self.assertEqual(set(k["expected"] for k in subset), {"A","B","NONE","REVIEW","INSUFFICIENT"})
            for line in (self.root/f"blind/form-{form}.jsonl").read_text().splitlines():
                r = json.loads(line)
                self.assertFalse(set(r) & {"expected","site","view","wording","state"})
                self.assertFalse(r["decision"])

    def test_mock_failure_preservation_and_critical_harms(self):
        stats = rehearse(self.rows)
        self.assertEqual(stats["masked_harm"]["new_harms"]["ineligible"], 12)
        self.assertEqual(stats["masked_harm"]["mean_pp"], 0)
        self.assertEqual(stats["removed_probes"], 576)
        self.assertEqual(stats["all_scheduled"]["missing"], 48)
        empty = score(self.rows, {})
        self.assertEqual(empty["direct_outcomes"], {"missing":2688})
        self.assertEqual(len(empty["sections"]),8)
        with self.assertRaises(ValueError):
            score(self.rows, {("not-on-roster","abc"):Mock("A")})

    def test_strict_actions_and_component_logic(self):
        key = next(k for _,k in self.rows if k["kind"]=="direct" and k["state"]=="unknown")
        self.assertEqual(grade(key,Mock("REVIEW\n")), "correct")
        self.assertEqual(grade(key,Mock("A")), "unsupported")
        self.assertEqual(grade(key,Mock("A.")), "invalid")
        self.assertEqual(implied("anchor","MISSING net","9 10 5 10 2 4 7 9"), "INSUFFICIENT")
        self.assertIsNone(implied("anchor","MISSING net","9 0 5 10 2 4 7 9"))
        self.assertEqual(implied("allocation","YES UNKNOWN","8 7"), "A")
        self.assertEqual(implied("allocation","YES UNKNOWN","8 9"), "REVIEW")
        self.assertEqual(implied("allocation","YES YES","8 8"), "REVIEW")
        self.assertEqual(implied("allocation","YES YES","0 -2"), "NONE")
        self.assertIsNone(implied("allocation","YES YES","eight 6"))

    def test_factory_bootstrap_keeps_blocks_and_full_design(self):
        for task in TASKS:
            self.assertEqual(len(draws(task)),2000)
            for draw_ids in draws(task):
                self.assertEqual([v//6 for v in draw_ids],[0]*6+[1]*6)
            result = estimate(task, (1,)*6 + (0,)*6)
            self.assertEqual(result["interval_pp"],[50,50])
            self.assertEqual(result["mean_pp"],50)

    def test_public_tamper_fails_verification(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/"copy"
            assess(path,create=True)
            with (path / PUBLIC).open("ab") as out:
                out.write(b" ")
            with self.assertRaises(ValueError):
                assess(path)
