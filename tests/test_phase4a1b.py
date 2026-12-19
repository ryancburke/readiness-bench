"""Independent structural checks and negative controls for the offline 4A.1b panel."""

from collections import Counter, defaultdict
from dataclasses import replace
from html import unescape
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from readiness_bench.artifacts import jsonl
from readiness_bench.phase4a1 import review as forms, scoring
from readiness_bench.phase4a1.reference import check
from readiness_bench.phase4a1.v2 import panel as previous
from readiness_bench.phase4a1.v2.generate import decode as old_decode
from readiness_bench.phase4a1b import analysis, guards, review, shortcuts
from readiness_bench.phase4a1b.config import BLOCKS, PROOF, STOP, VIEWS, block_for, decode
from readiness_bench.phase4a1b.panel import coverage, lexical_edit, load, verify
from readiness_bench.phase4a1b.stopping import match


class StructuralTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.root = cls.folder/"panel"
        cls.manifest = verify(cls.root, create=True)
        cls.panel, cls.links = load(cls.root)
        cls.lookup = {k["id"]: (p["prompt"], k) for p, k in cls.panel}

    def test_scoped_pins_unique_prompts_and_private_keys(self):
        match("manifest.json", self.manifest)
        self.assertEqual(len(self.lookup), 80136)
        self.assertEqual(len(self.links), 70560)
        self.assertEqual(self.manifest["models_invoked"], 0)
        self.assertEqual(len({m["prompt"] for m, k in self.panel}), len(self.panel))
        for m, k in self.panel:
            self.assertEqual(set(m), {"prompt", "id"})
            self.assertEqual(k["id"], m["id"])
            self.assertNotRegex(m["prompt"], r"phase4a|ground.truth|[0-9a-f]{32}|expected|factory [0-9]")
        with self.assertRaises(FileExistsError):
            verify(self.root, create=True)
        with self.assertRaises(ValueError):
            previous.load(self.root)
        with self.assertRaises(ValueError):
            match("manifest.json", dict(self.manifest, models_invoked=1))
        file = self.root/"private/physical.jsonl"
        with file.open("r+b") as fp:
            first = fp.read(1)
            try:
                fp.seek(0)
                fp.write(b" ")
                fp.flush()
                with self.assertRaises(ValueError):
                    load(self.root)
            finally:
                fp.seek(0)
                fp.write(first)

    def test_histories_cover_meter_days_and_physical_allocations(self):
        sources = {r["site"]: r for r in map(json.loads, (self.root/"private/physical.jsonl").read_bytes().splitlines())}
        orders, cells, movement = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
        for msg, key in self.panel:
            if (key["view"], key["guidance"], key["task"], key["state"]) != ("EDGE", "goal", "action", "group_all"):
                continue
            variant = key["variant"]
            if variant not in ("base", "meter_ids", "later_line", "transfer"):
                continue
            p = decode(msg["prompt"]).parsed
            f = p.facts
            row = sources[key["site"]]
            block = row["generator"]
            self.assertEqual(block, block_for(key["site"]))
            grid = {}
            for a in f.assignments:
                for day in range(a.start, a.end):
                    self.assertNotIn((a.meter, day), grid)
                    grid[a.meter, day] = a.line
            self.assertEqual(len(grid), 20*len(f.meters))
            actual = [grid[r.meter, r.day] for r in f.runs]
            base = [e["line"] for e in row["events"]]
            alternative = {"meter_ids": row["exchanged_lines"], "later_line": row["reissued_lines"],
                           "transfer": [e["delayed_line"] for e in row["events"]]}
            self.assertEqual(actual, alternative.get(variant, base))
            if variant != "base":
                self.assertEqual(sum(a != b for a, b in zip(base, actual)), 2 if variant == "meter_ids" else 1)
                continue
            worlds = [check(replace(f, notices=())).worlds[i] for i in range(2)]
            margins = []
            for w in worlds:
                a, b = w.a_kg*w.b_kwh, w.b_kg*w.a_kwh
                gap = 100*abs(a-b)/max(a, b)
                self.assertTrue(0 < gap <= 3 or 5 <= gap <= 65)
                margins.append("near" if gap <= 3 else "wide")
            pair = tuple(w.choice for w in worlds)
            cells[block][len(f.meters), pair, tuple(margins)] += 1
            orders[block][p.order, pair] += 1
            self.assertEqual(set(f.meters), {r.meter for r in f.runs})
            for m in f.meters:
                movement[block][sum(grid[m, i] != grid[m, i+1] for i in range(1, 20))] += 1
        for block in BLOCKS:
            self.assertEqual(len(cells[block]), 48)
            self.assertEqual(set(cells[block].values()), {1})
            self.assertEqual(len(orders[block]), 24)
            self.assertEqual(set(orders[block].values()), {2})
            self.assertEqual(set(movement[block]), {0, 1, 2})

    def test_invalid_records_are_rejected_without_widening_previous_grammar(self):
        text = next(p["prompt"] for p, k in self.panel if k["view"] == "L5" and k["variant"] == "base")
        f = decode(text).parsed.facts
        with self.assertRaises(ValueError):
            old_decode(text)
        for bad in (text.replace("M1 -> type Meter\n", ""), text.replace("meter M1", "meter M7", 1),
                    text.replace("Adjacent assignments", "Successive assignments", 1)):
            self.assertNotEqual(bad, text)
            with self.assertRaises(ValueError):
                decode(bad)
        for bad in (f.assignments[1:], f.assignments+(f.assignments[0],),
                    (f.assignments[0]._replace(start=2), *f.assignments[1:])):
            with self.assertRaises(ValueError):
                replace(f, assignments=bad).validate()

    def test_exact_edits_and_reduced_information_collisions(self):
        def roster_projection(f):
            return f.runs, f.assignments[0], tuple(a.start for a in f.assignments[1:]), f.notices, f.parent, f.report
        visited = Counter()
        for link in self.links:
            if link["task"] != "action" or link["kind"] not in analysis.EXTRA:
                continue
            kind = link["kind"]
            a, ka = self.lookup[link["first"]]
            b, kb = self.lookup[link["second"]]
            self.assertEqual(ka["expected"] != kb["expected"], link["changes"])
            for field in ("task", "site", "view", "guidance"):
                self.assertEqual((ka[field], kb[field]), (link[field], link[field]))
            self.assertNotEqual(a, b)
            x, y = decode(a).parsed.facts, decode(b).parsed.facts
            visited[kind, link["view"], link["guidance"]] += 1
            if kind in ("meter_ids", "later_line"):
                self.assertEqual(roster_projection(x), roster_projection(y))
                field = "meter" if kind == "meter_ids" else "line"
                diff = [(old, new) for old, new in zip(x.assignments, y.assignments) if old != new]
                self.assertEqual(len(diff), 2 if field == "meter" else 1)
                for old, new in diff:
                    self.assertGreater(old.start, 1)
                    self.assertEqual(old._replace(**{field: getattr(new, field)}), new)
            else:
                self.assertEqual((x.runs, x.assignments, x.parent), (y.runs, y.assignments, y.parent))
                if kind in ("local_agreement", "unbacked_rule", "plant_duplicate", "plant_balanced",
                            "inherited_duplicate", "inherited_other", "inherited_balanced"):
                    self.assertEqual(shortcuts.policy_signature(x), shortcuts.policy_signature(y))
                if kind in ("local_agreement", "unbacked_rule", "plant_balanced", "inherited_balanced"):
                    self.assertEqual(Counter(n.rule for n in x.notices), Counter(n.rule for n in y.notices))
                if kind.startswith("irrelevant"):
                    [(old, new)] = [(i, j) for i, j in zip(x.notices, y.notices) if i != j]
                    self.assertNotIn(old.scope, ("P1", x.parent))
                    self.assertEqual(old._replace(start=x.report), new)
                    self.assertEqual(check(x), check(y))
                if kind == "local_agreement":
                    parent = next(n.rule for n in y.notices if n.scope == y.parent and n.start <= y.report < n.end)
                    self.assertNotEqual(check(x).worlds[0].rule, parent)
                    self.assertEqual(check(y).worlds[0].rule, parent)
                if kind == "local_without_parent":
                    self.assertFalse(any(n.scope == y.parent and n.start <= y.report < n.end for n in y.notices))
                    self.assertEqual(check(x).authority, "MISSING")
                    self.assertTrue(check(y).authority.startswith("PLANT_"))
        self.assertEqual(len(visited), len(analysis.EXTRA)*len(VIEWS)*2)
        with self.assertRaises(ValueError):
            coverage([l for l in self.links if l["kind"] != "irrelevant_conflict"])
        with self.assertRaises(ValueError):
            lexical_edit("meter_ids", "M1 M2 13", "M2 M1 14", 18)

    def test_every_registered_fault_fails_in_both_blocks(self):
        report = guards.audit(self.panel, self.links)
        match("guards.json", report)
        self.assertEqual(len(guards.LEGACY), 28)
        for block in BLOCKS:
            result = report["blocks"][block]
            self.assertEqual(set(result["faults_exposed"]), guards.LEGACY |
                             {"count_policy", "partial_roster", "reduced", "always_switch"})
            self.assertEqual(result["base_actions_per_view"]["count_policy"]["exact"], 384)
            pairs = result["pairs_per_view_and_guidance"]
            self.assertEqual(pairs["irrelevant_conflict.count_policy.stable"]["unsupported_choice"], 24)
            self.assertEqual(pairs["irrelevant_duplicate.count_policy.stable"]["unnecessary_abstention"], 24)
            for label, c in pairs.items():
                kind, method, sensitivity = label.split(".")
                if sensitivity == "changed":
                    with self.assertRaises(ValueError):
                        guards.enforce(kind, method, True, dict(c, both_correct=c["pairs"]))
                    if method in ("reduced", "count_policy", "always_switch", "partial_roster"):
                        self.assertEqual((c["both_correct"], c["same_prediction"]), (0, c["pairs"]))
            for c in self.manifest["design_checks"][block]["by_intervention"].values():
                self.assertGreaterEqual(c["changed_factories"], STOP["minimum_moving_sites"])
                self.assertGreaterEqual(c["stable_factories"], STOP["minimum_stable_sites"])
                self.assertGreaterEqual(c["wide_reversals"], STOP["minimum_clear_moving_sites"])

    def test_lengths_and_cue_screen(self):
        report = analysis.tokens(self.root)
        match("budget.json", report)
        for record in report["models"].values():
            self.assertGreater(record["margin"], 0)
            for name in (*analysis.EXTRA, "transfer", "guidance", "additional_guidance", "probe_pairs"):
                deltas = record["paired_deltas"][name]
                self.assertEqual(deltas["n"], deltas["equal"])
        match("screen.json", analysis.screen(self.panel))
        with self.assertRaises(ValueError):
            analysis.tokens(self.root, previous.PROOF/"receipts.json")

    def test_coordinator_and_separate_blind_forms(self):
        page, blind = self.folder/"inspect.html", self.folder/"blind"
        receipt = review.assemble(self.root, page)
        match("inspection.json", receipt)
        body = page.read_text()
        self.assertIn("null", body)
        self.assertNotRegex(body, r"None|<script|(?:href|src)=")
        answers = list(map(unescape, re.findall(r"<b>(.*?)</b>", body)))
        texts = [unescape(re.sub("</?mark>", "", t)) for t in re.findall(r"<pre>(.*?)</pre>", body, re.S)]
        keys = {p["prompt"]: k for p, k in self.panel}
        used = {keys[t]["site"] for t in texts}
        self.assertEqual((len(used), len(set(texts))), (24, 48))
        for t, answer in zip(texts, answers, strict=True):
            self.assertEqual(scoring.decode_reply(keys[t]["task"], answer), keys[t]["expected"])
        match("forms.json", forms.worksheets(self.root, blind, **review.OPTIONS))
        for codes, cases in forms.rotations(self.root, **review.OPTIONS):
            self.assertTrue(used.isdisjoint(k["site"] for p, k in cases))
            self.assertEqual({k["view"] for p, k in cases}, set(VIEWS))
            for code in codes:
                content = (blind/f"review-{code}.html").read_text()
                self.assertNotRegex(content, r"ground.truth|private/|expected|[0-9a-f]{32}|@CODE@|@CASES@")

    def test_structural_scores_keep_both_generators_and_all_failures(self):
        mock = jsonl(dict(id=k["id"], source="MOCK/oracle", response=review.wire(k["expected"]))
                     for _, k in self.panel)
        result = analysis.score(self.panel, self.links, mock)
        self.assertEqual(result["provenance_label"], "MOCK/oracle")
        self.assertEqual(result["received"], result["scheduled"])
        for block in result["blocks"].values():
            self.assertEqual(block["physical_factories"], 48)
            for c in block["structural_factories"].values():
                self.assertEqual(c["all_structural_actions_correct"], 48)
            for c in block["pairs"].values():
                self.assertEqual(c["both_correct"], c["scheduled_pairs"])
        ids = [l["first"] for l in self.links if l["task"] == "action" and l["kind"] == "meter_ids"
               and l["view"] == "L0" and l["guidance"] == "goal"]
        partial = jsonl([dict(id=ids[0], error="timeout"), dict(id=ids[-1], response="bad")])
        r = analysis.score(self.panel, self.links, partial)
        self.assertEqual(r["received"], 2)
        self.assertEqual(r["blocks"][BLOCKS[0]]["issues"]["failed"], [ids[0]])
        self.assertEqual(r["blocks"][BLOCKS[1]]["issues"]["invalid"], [ids[-1]])
        for b in r["blocks"].values():
            self.assertEqual(b["structural_factories"]["L0.goal"]["any_missing"], 48)
        with self.assertRaises(ValueError):
            analysis.score(self.panel, self.links, partial+partial)
