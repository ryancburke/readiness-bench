"""Independent counterchecks on the exposed Phase 4A.1c development instrument."""

from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
from html import unescape
from itertools import product
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from readiness_bench.artifacts import jsonl
from readiness_bench.phase4a1 import review as forms, scoring
from readiness_bench.phase4a1b import panel as previous
from readiness_bench.phase4a1c import analysis, guards, panel, review
from readiness_bench.phase4a1c.config import BLOCKS, PLAN, VIEWS, block_for, decode
from readiness_bench.phase4a1c.stopping import match


class BoundedCorrections(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.root = cls.folder/"panel"
        cls.manifest = panel.verify(cls.root, create=True)
        cls.rows, cls.links = panel.load(cls.root)
        cls.lookup = {k["id"]: (m["prompt"], k) for m, k in cls.rows}

    def test_pins_unique_public_schedule_and_negative_controls(self):
        match("manifest.json", self.manifest)
        self.assertEqual(len(self.lookup), 170184)
        self.assertEqual(len(self.links), 197568)
        self.assertEqual(len({t for t, _ in self.lookup.values()}), len(self.lookup))
        self.assertTrue(all(set(m) == {"prompt", "id"} and m["id"] == k["id"] for m, k in self.rows))
        self.assertFalse(any("phase4a" in t or "expected" in t or "factory " in t for t, _ in self.lookup.values()))
        with self.assertRaises(FileExistsError):
            panel.verify(self.root, create=True)
        with self.assertRaises(ValueError):
            previous.load(self.root)
        with self.assertRaises(ValueError):
            match("manifest.json", dict(self.manifest, models_invoked=1))
        with self.assertRaises(ValueError):
            panel.coverage([l for l in self.links if l["kind"] != "other_opp_date"])
        with self.assertRaises(ValueError):
            panel.lexical("end", "N1 19 RED", "N1 20 BLUE", 19)

    def test_all_four_paths_and_actual_physical_movements(self):
        records = {r["site"]: r for r in map(json.loads, (self.root/"private/physical.jsonl").read_bytes().splitlines())}
        sequences = defaultdict(set)
        for msg, key in self.rows:
            if (key["task"], key["view"], key["guidance"], key["state"]) != ("action","L5","goal","group_all"):
                continue
            variant = key["variant"]
            if variant not in PLAN["histories"]:
                continue
            f = decode(msg["prompt"]).parsed.facts
            row = records[key["site"]]
            self.assertEqual(row["generator"], block_for(key["site"]))
            grid = {}
            for a in f.assignments:
                for day in range(a.start, a.end):
                    self.assertNotIn((a.meter, day), grid)
                    grid[a.meter, day] = a.line
            self.assertEqual(len(grid), 20*len(f.meters))
            observed = [grid[r.meter, r.day] for r in f.runs]
            expected = ([r["line"] for r in row["events"]] if variant == "base"
                        else row["three_intervals"][variant])
            self.assertEqual(observed, expected)
            [meter] = [m for m, n in Counter(a.meter for a in f.assignments).items() if n == 3]
            a, b, c = sorted((a for a in f.assignments if a.meter == meter), key=lambda x:x.start)
            self.assertTrue(all(any(r.meter == meter and p.start <= r.day < p.end for r in f.runs)
                                for p in (a, b, c)))
            sequences[key["site"]].add((a.line != b.line, b.line != c.line))
        self.assertEqual(len(sequences), 96)
        self.assertTrue(all(seq == set(product((True, False), repeat=2)) for seq in sequences.values()))

    def test_independent_labels_and_expiry_semantics(self):
        cells = defaultdict(set)
        for msg, k in self.rows:
            if (k["task"], k["guidance"], k["view"]) != ("action", "goal", "L4"):
                continue
            state, v = k["state"], k["variant"]
            with_parent = state in ("plant_all", "plant_normal") and v in (
                "base", "active_only", "expired_only", "local_agree")
            alone = state == "missing" and v in ("local_alone", "local_alone_flip", "active_only", "expired_only")
            if not (with_parent or alone):
                continue
            f = decode(msg["prompt"]).parsed.facts
            [active] = [n for n in f.notices if n.scope == "P1" and n.start <= f.report < n.end]
            [expired] = [n for n in f.notices if n.scope == "P1" and n.end <= f.report]
            cells[k["site"], state].add((active.rule, expired.rule))
            self.assertEqual(k["authority"], "PLANT_"+active.rule)
        self.assertEqual(len(cells), 96*3)
        self.assertTrue(all(v == set(product(("ALL", "NORMAL"), repeat=2)) for v in cells.values()))
        observed = Counter()
        for link in self.links:
            if link["task"] != "action" or link["view"] != "EDGE" or link["guidance"] != "steps":
                continue
            name = link["kind"]
            if name not in panel.KINDS:
                continue
            left, a = self.lookup[link["first"]]
            right, b = self.lookup[link["second"]]
            x,y = decode(left).parsed.facts, decode(right).parsed.facts
            self.assertEqual(x.runs, y.runs)
            self.assertEqual((x.report,x.parent), (y.report,y.parent))
            if name.endswith("_expiry") or name.endswith("_past"):
                [(first, second)] = [(u,v) for u,v in zip(x.notices,y.notices,strict=True) if u != v]
                self.assertEqual(first.scope, x.parent)
                self.assertEqual(first._replace(end=first.end+1), second)
                self.assertEqual(first.end, x.report-int(name.endswith("_past")))
                self.assertEqual(a["authority"] != b["authority"],
                                 name in ("conflict_expiry", "sole_expiry"))
            if name.startswith("other_"):
                [(first, second)] = [(u,v) for u,v in zip(x.notices,y.notices,strict=True) if u != v]
                self.assertNotIn(first.scope, ("P1",x.parent))
                self.assertEqual(a["worlds"],b["worlds"])
                self.assertEqual(a["authority"],b["authority"])
                if name.endswith("date"):
                    self.assertEqual(len({n.rule for n in y.notices if n.scope == first.scope
                                          and n.start <= y.report < n.end}), 2)
            if name == "local_compensated":
                self.assertEqual(Counter(n.rule for n in x.notices),Counter(n.rule for n in y.notices))
            if x.assignments != y.assignments:
                self.assertEqual(x.assignments[0], y.assignments[0])
                self.assertEqual(x.notices, y.notices)
            observed[name] += 1
        self.assertEqual(set(observed), set(panel.KINDS))

    def test_exact_rates_tied_displays_and_one_reading_edits(self):
        cells = defaultdict(set)
        for l in self.links:
            if (l["kind"],l["task"],l["view"]) != ("round_reverse","metric","L0"):
                continue
            (x,a),(y,b) = (self.lookup[l[side]] for side in ("first","second"))
            first, second = decode(x).parsed.facts, decode(y).parsed.facts
            [(r,t)] = [(r,t) for r,t in zip(first.runs,second.runs,strict=True) if r != t]
            self.assertEqual(r._replace(kwh=r.kwh+2), t)
            self.assertEqual(first.assignments, second.assignments)
            self.assertEqual(first.notices, second.notices)
            e,m,f,n,ra,rb = a["expected"]
            self.assertEqual(ra, rb)
            self.assertIn(ra, [600,1200])
            self.assertEqual(b["expected"][4:], [ra,rb])
            left = Fraction(e,m)-Fraction(f,n)
            right = Fraction(b["expected"][0],m)-Fraction(b["expected"][2],n)
            self.assertEqual(left, -right)
            self.assertNotEqual(left, 0)
            cells[block_for(l["site"])].add((ra, m>n, left>0, a["authority"].split("_")[1]))
        self.assertEqual({k:len(v) for k,v in cells.items()},dict.fromkeys(BLOCKS,16))

    def test_falsification_and_fail_closed(self):
        evidence = guards.audit(self.rows, self.links)
        match("guards.json", evidence)
        for block, result in evidence["blocks"].items():
            stats = result["pairs_per_view_and_guidance"]
            self.assertEqual(stats["local_active"]["changed"],48)
            self.assertEqual(stats["local_expired"]["changed"],0)
            self.assertEqual(stats["local_expired"]["inactive"]["wrong_choice"],48)
            self.assertEqual(stats["sole_expiry"]["open_ended"]["unsupported_choice"],24)
            self.assertEqual(stats["conflict_expiry"]["open_ended"]["unnecessary_abstention"],24)
            for name in guards.CORE:
                self.assertEqual(stats[name]["combined"]["joint_changed"],0)
                bad = deepcopy(stats)
                bad[name]["combined"]["joint_changed"] = 1
                with self.assertRaises(ValueError):
                    guards.enforce(bad)
            bad = deepcopy(stats)
            bad["other_opp_date"]["clear_deferrals"] = 0
            with self.assertRaises(ValueError):
                guards.enforce(bad)

    def test_review_copy_and_blind_rotations(self):
        page, blind = self.folder/"inspect.html", self.folder/"blind"
        report = review.assemble(self.root, page)
        match("inspection.json", report)
        html = page.read_text()
        self.assertNotRegex(html, "None|<script|(?:href|src)=")
        texts = [unescape(re.sub("</?mark>", "", t)) for t in re.findall(r"<pre>(.*?)</pre>", html, re.S)]
        answers = list(map(unescape, re.findall(r"<b>(.*?)</b>", html)))
        self.assertEqual(len(set(texts)),48)
        keys = {m["prompt"]:k for m,k in self.rows}
        for t,r in zip(texts,answers,strict=True):
            self.assertEqual(scoring.decode_reply(keys[t]["task"], r),keys[t]["expected"])
        self.assertTrue(all(guards.clear(keys[t]) for t in texts[:36]))
        match("forms.json", forms.worksheets(self.root,blind,**review.OPTIONS))
        for codes, cases in forms.rotations(self.root, **review.OPTIONS):
            self.assertEqual({k["view"] for _,k in cases},set(VIEWS))
            self.assertTrue({keys[t]["site"] for t in texts}.isdisjoint(k["site"] for _,k in cases))
            for code in codes:
                body=(blind/f"review-{code}.html").read_text()
                self.assertNotRegex(body, r"ground.truth|private/|expected|[0-9a-f]{32}|@CODE@|@CASES@")

    def test_token_receipt_and_tamper(self):
        match("budget.json",analysis.tokens(self.root))
        other = self.folder/"stale.json"
        other.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            analysis.tokens(self.root,other)

    def test_scoring_includes_new_endpoints_and_preserves_failures(self):
        ids=[l["second"] for l in self.links if l["kind"]=="group_middle" and l["view"]=="L0"
             and l["task"]=="action" and l["guidance"]=="goal"]
        corrections={ids[0]:dict(error="failure"),ids[-1]:dict(response="invalid")}
        mock=jsonl(dict(id=k["id"],source="MOCK/oracle",
                        **corrections.get(k["id"],dict(response=review.wire(k["expected"]))))
                   for _,k in self.rows if k["id"]!=ids[3])
        result=analysis.score(self.rows,self.links,mock)
        self.assertEqual(result["scheduled"]-result["received"],1)
        for block in result["blocks"].values():
            self.assertEqual(block["structural_factories"]["L5.goal"]["all_structural_actions_correct"],48)
            self.assertLess(block["structural_factories"]["L0.goal"]["all_structural_actions_correct"],48)
        for label,i in (("failed",0),("invalid",-1),("missing",3)):
            subs=result["blocks"][block_for(self.lookup[ids[i]][1]["site"])]
            self.assertEqual(subs["issues"][label],[ids[i]])
        with self.assertRaises(ValueError):
            analysis.score(self.rows,self.links,jsonl([dict(id=ids[0],response="A")]*2))
