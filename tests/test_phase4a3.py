"""Offline regression and falsification checks on the two exposed development tasks."""

from collections import Counter
from dataclasses import replace
from html import unescape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from readiness_bench.artifacts import jsonl
from readiness_bench.phase4a3 import PLAN, PROOF, VIEWS
from readiness_bench.phase4a3 import allocation, anchor, audit, economics, evidence, panel, portfolio, scoring
from readiness_bench.phase4a3 import paths, sensitivity
from readiness_bench.artifacts import json_bytes
from readiness_bench.phase4a3 import __main__ as cli


class Phase4A3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files,cls.stop = cli.package()
        cls.rows = list(zip(*(map(json.loads,cls.files[name].splitlines())
                              for name in ("prompts.jsonl","private/key.jsonl")),strict=True))
        cls.cells = audit.index(cls.rows)
        cls.design = json.loads(cls.files["design.json"])
        cls.mock = json.loads(cls.files["rehearsal.json"])

    def cell(self,task,i,state,v="L4",g="goal",edit="core"):
        return self.cells[task,i,state,v,g,edit]

    def test_receipts_and_denominators(self):
        for k in cli.RECEIPTS:
            self.assertEqual(self.files[k+".json"],(PROOF/(k+".json")).read_bytes())
        self.assertEqual((self.stop["model_calls"], self.stop["inference_authorized"]),(0,False))
        self.assertEqual(self.stop["decision"],"hold_for_independent_review")
        self.assertEqual(len(self.rows),19368)
        self.assertEqual(self.stop["matched"],9408)
        self.assertEqual(self.design["families"]["anchor"]["matched"],4032)
        self.assertEqual(self.design["families"]["allocation"]["matched"],5376)
        for msg,k in self.rows:
            self.assertEqual(set(msg),{"id","prompt"})
            self.assertNotIn(k["id"],msg["prompt"])
            self.assertNotRegex(msg["prompt"], r'(?i)expected(?! (?:net )?benefit)|"worlds"|correct answer|source ticket')
            self.assertNotIn("MOCK",msg["prompt"])
        with self.assertRaises(ValueError):
            audit.index(self.rows+[self.rows[0]])
        with self.assertRaises(ValueError):
            scoring.score(self.rows[1:],b"")

    def test_membership_and_voting(self):
        for block in PLAN["anchor_blocks"]:
            result=self.design["anchor"][block]
            self.assertEqual(result["membership_changes"],12)
            self.assertEqual(result["vote_decisive_errors"],24)
            self.assertEqual(result["expiry_decisive_errors"],24)
            self.assertEqual(result["duplicate_vote_errors"],24)
            self.assertEqual(result["revision_invariant"]+result["revision_changes"],48)
        site=list(anchor.factories())[6]
        d,k=anchor.source(site,"group_all")
        other,rev=anchor.source(site,"group_normal")
        self.assertEqual({name for name in d if d[name]!=other[name]},{"Membership"})
        self.assertEqual((k["expected"],rev["expected"]),("A","B"))
        p,truth=anchor.source(site,"plant_all","duplicate")
        self.assertEqual(anchor.solve(p,shortcut="vote")["expected"],"B")
        self.assertEqual(truth["expected"],"A")

    def test_as_of_and_information_repair(self):
        def answer(i,edit):
            return self.cell("anchor",i,"group_all",edit=edit)[1]
        for edit in PLAN["revision"][:3]+["expired_revision"]:
            self.assertNotEqual(answer(8,"core")["expected"],answer(8,edit)["expected"])
        self.assertEqual(answer(8,"uncertified")["expected"],"INSUFFICIENT")
        self.assertNotEqual(answer(7,"uncertified")["expected"],"INSUFFICIENT")
        self.assertEqual(answer(1,"pending")["expected"],"INSUFFICIENT")
        self.assertNotEqual(answer(4,"pending")["expected"],"INSUFFICIENT")
        self.assertEqual(sum(r["repair_changes"] for r in self.design["anchor"].values()),37)
        self.assertEqual(sum(r["revision_changes"] for r in self.design["anchor"].values()),26)

    def test_worked_portfolio_and_exact_costs(self):
        unit=list(portfolio.portfolios())[24]
        for state,y in (("covered","A"),("expired","B"),("backup","A"),("incomplete","REVIEW"),
                        ("complete","B"),("unknown","REVIEW"),("robust","B"),("tie","REVIEW"),
                        ("uneconomic","NONE"),("neither_covered","NONE"),("tariff","B"),("late_tariff","A")):
            data,key=portfolio.source(unit,state)
            self.assertEqual(key["expected"],y)
            self.assertEqual(key,allocation.solve(data))
        d,k=portfolio.source(unit,"covered")
        self.assertEqual(k["worlds"][0]["net"],{"A":106760000,"B":73880000})
        self.assertEqual(economics.loss(dict(k,task="allocation"),"wrong","B"),32.88)
        self.assertEqual(economics.loss(dict(k,task="allocation"),"wrong","NONE"),106.76)
        self.assertEqual(allocation.optimise(allocation.graph(d,skip_bridge=True))["expected"],"NONE")
        d,_=portfolio.source(unit,"shared_twice")
        self.assertEqual(allocation.optimise(allocation.graph(d,count_duplicates=True))["expected"],"B")
        with self.assertRaises(ValueError):
            allocation.optimise(replace(allocation.graph(d),coverage=dict(A="unknown",B="unknown")))

    def test_path_endpoints_without_changing_contracts(self):
        report=paths.audit()
        self.assertEqual(json_bytes(report,pretty=True),(PROOF/"path-checks.json").read_bytes())
        self.assertEqual(report["edited_presentations"],672)
        self.assertEqual(report["pairs"]["chain"],{"changed":24,"invariant":24})

    def test_unit_resampling_for_cost_contrasts(self):
        report=sensitivity.sensitivity(self.rows)
        self.assertEqual(json_bytes(report,pretty=True),(PROOF/"sensitivity.json").read_bytes())
        self.assertTrue(report["scenarios"]["none"]["1000"]["degenerate"])
        self.assertGreater(report["scenarios"]["repair"]["1000"]["percentiles"][0],0)

    def test_graph_table_and_service_failures(self):
        for task,state in (("anchor","plant_all"),("allocation","covered")):
            msg,_=self.cell(task,25,state,"L5")
            t=msg["prompt"]
            for bad in (t.replace(" | "," | bogus 1 | "),t.replace(" -> type "," -> badtype ",1),
                        t.replace("Days include start","Days exclude start")):
                with self.assertRaises(ValueError):
                    panel.resolve(bad)
            served,_=self.cell(task,25,state,edit="totals")
            with self.assertRaises(ValueError):
                panel.resolve(served["prompt"].replace("Computed records\n","Computed records\nwrong\n"))
            for view in VIEWS:
                message,key=self.cell(task,25,state,v=view)
                d,label,style,y=panel.resolve(message["prompt"])
                self.assertEqual(y["expected"],key["expected"])
                self.assertEqual(label,view)
                self.assertEqual(evidence.render(d,label,style),message["prompt"])

    def test_positions_lengths_and_controls(self):
        budget=json.loads(self.files["budget.json"])
        for m,report in budget["models"].items():
            self.assertEqual(report["count"],19368)
            self.assertGreater(report["spare"],0)
            for task in ("anchor","allocation"):
                self.assertGreater(report["paired_deltas"][task+"/graph_minus_catalogue"][0],0)
                self.assertLess(report["paired_deltas"][task+"/core_graph_minus_spaced"][1],0)
        self.assertFalse(budget["exact_length_match"])
        for v in self.design["balance"].values():
            self.assertEqual(set(v["correct_slots"].values()),{48})

    def test_scoring_fails_closed(self):
        k=self.cell("allocation",1,"unknown")[1]
        for record,label in ((None,"missing"),({"error":"timeout"},"failed"),
                             ({"response":" NONE "},"unsupported"),({"response":"REVIEW"},"appropriate_review"),
                             ({"response":"INSUFFICIENT"},"invalid"),({"response":"review"},"invalid"),
                             ({"response":"A or B"},"invalid")):
            self.assertEqual(scoring.classify(k,record)[0],label)
        with self.assertRaises(ValueError):
            scoring.score(self.rows,jsonl([dict(id=k["id"],source="RECORDED",response="A")]))
        with self.assertRaises(ValueError):
            scoring.score(self.rows,jsonl([dict(id=k["id"],source="MOCK/oracle",response="NONE")]*2))

    def test_mock_gate_and_factorial_weights(self):
        self.assertEqual(self.mock["flawless"]["status"],"inconclusive")
        self.assertEqual(self.mock["flawless"]["family"],186)
        faults=self.mock["faults"]
        for name in ("repair","coverage","lost_slot"):
            self.assertEqual(faults[name]["status"],"point_failure")
            self.assertGreater(faults[name]["cost"]["extra_cost"]["1000"],0)
        self.assertEqual(faults["repair"]["outcomes"]["categories"]["unsupported"],111)
        self.assertEqual(faults["diagnostic"]["status"],"hold_diagnostics")
        self.assertEqual(faults["guidance"]["primary"]["scheduled"]["interaction_pp"],100)
        self.assertEqual(faults["outages"]["primary"]["scheduled"]["pairs"],384)
        self.assertEqual(faults["outages"]["outcomes"]["categories"]["missing"],1020)

    def test_fixed_costs_sunk_and_reused(self):
        cfg=economics.C["scenarios"]
        self.assertEqual(economics.overhead("4b","L4",cfg["new"])[0],200)
        self.assertEqual(economics.overhead("4b","L4",cfg["existing_catalogue"])[0],50)
        self.assertEqual(economics.overhead("4b","L5",cfg["new"])[0],490)
        self.assertEqual(economics.overhead("4b","L5",cfg["four_workflows"])[0],122.5)
        self.assertEqual(self.mock["idealised_delta"]["extra_cost"]["1000"],-.12)
        self.assertEqual(self.mock["idealised_delta"]["extra_cost"]["10000"],.015)

    def test_blind_separation_and_case_rotation(self):
        sheets=json.loads(self.files["private/readers.json"])
        self.assertEqual(len(sheets),14)
        counter=Counter()
        for code,entries in sheets.items():
            raw=self.files["blind/"+code+".html"].decode()
            self.assertNotRegex(raw,r"<script|href=|expected(?! (?:net )?benefit)|Reveal the|Coordinator")
            self.assertEqual(len(entries),7)
            self.assertEqual({e["view"] for e in entries},set(VIEWS))
            for text,e in zip(re.findall(r"<pre>(.*?)</pre>",raw,re.S),entries,strict=True):
                self.assertEqual(panel.resolve(unescape(text))[3]["expected"],e["expected"])
                counter[e["task"],e["item"],e["view"]]+=1
        self.assertEqual(len(counter),98)
        self.assertEqual(set(counter.values()),{1})
        pairs=json.loads(self.files["private/pairs.json"])
        originals={m["id"]:m["prompt"] for m,k in self.rows}
        page=self.files["private/inspect.html"].decode()
        prompts=[unescape(re.sub("</?mark>","",t)) for t in re.findall("<pre>(.*?)</pre>",page,re.S)]
        self.assertEqual(len(pairs),24)
        self.assertEqual(prompts,[originals[i] for pair in pairs for i in pair])

    def test_exclusive_creation_and_integrity(self):
        with TemporaryDirectory() as temp, patch.object(cli,"package",return_value=(self.files,self.stop)):
            dest=Path(temp)/"review"
            self.assertEqual(cli.assess(dest,True),cli.assess(dest))
            with self.assertRaises(ValueError):
                cli.assess(dest,True)
            k=dest/"private/key.jsonl"
            k.write_text("changed")
            with self.assertRaises(ValueError):
                cli.assess(dest)
            k.write_bytes(self.files["private/key.jsonl"])
            (dest/"blind/answer.txt").write_text("extra")
            with self.assertRaises(ValueError):
                cli.assess(dest)
