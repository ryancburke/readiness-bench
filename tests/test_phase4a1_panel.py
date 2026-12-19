"""Audit the pinned schedule and require resistance to the published v2 procedures."""

import json
import unittest
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.artifacts import jsonl
from readiness_bench.phase4a1 import budget, inspect, review, scoring
from readiness_bench.phase4a1.diagnostics import procedures, strategies
from readiness_bench.phase4a1.generate import PLAN, VIEWS
from readiness_bench.phase4a1.panel import PROOF, load, verify
from readiness_bench.phase4a1.surface import screen
from readiness_bench.phase4a1.text import decode


def answer(k):
    value = k["expected"]
    return json.dumps(value) if isinstance(value, list) else value


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields, self.sections, self.remote = set(), 0, []

    def handle_starttag(self, tag, attrs):
        info = dict(attrs)
        self.sections += int(tag == "section")
        if tag in ("input", "select"):
            self.fields.add(info["name"])
        if any(key in info for key in ("src", "action", "href")):
            self.remote.append(tag)


class PanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = TemporaryDirectory()
        cls.addClassCleanup(scratch.cleanup)
        cls.folder = Path(scratch.name)
        cls.root = cls.folder/"panel"
        cls.manifest = verify(cls.root, create=True)
        cls.panel, cls.links = load(cls.root)
        cls.by_id = {k["id"]: (p["prompt"], k) for p, k in cls.panel}
        cls.keys = [k for _, k in cls.panel]

    def test_pins_and_public_boundary(self):
        self.assertEqual(self.manifest, json.loads((PROOF/"manifest.json").read_bytes()))
        self.assertEqual((self.manifest["models_invoked"], PLAN["generation_budget"]), (0, 0))
        self.assertEqual(len(self.by_id), 32424)
        self.assertEqual(len({p["prompt"] for p, _ in self.panel}), len(self.by_id))
        self.assertEqual(len(self.links), 24864)
        inventories, views = defaultdict(set), defaultdict(set)
        for msg, key in self.panel:
            self.assertEqual(set(msg), {"id", "prompt"})
            self.assertEqual(msg["id"], key["id"])
            self.assertRegex(msg["id"], r"^[0-9a-f]{32}$")
            self.assertNotRegex(msg["prompt"], r"phase4a|ground.truth|[0-9a-f]{32}|expected|factory [0-9]")
            group = tuple(key[f] for f in ("site", "state", "task", "variant"))
            inventories[group].add((key["inventory"], str(key["expected"])))
            views[group].add(key["view"])
        self.assertTrue(all(len(v) == 1 for v in inventories.values()))
        self.assertTrue(all(v == set(VIEWS) for v in views.values()))

    def test_v1_calendar_and_end_only_shortcut_reproduces_before_correction(self):
        from readiness_bench.phase4a1.v2.guards import prior
        self.assertEqual(prior(self.panel), json.loads((PROOF/"v2"/"predecessor.json").read_bytes()))

    def test_text_counterfactuals_require_distinguishing_evidence(self):
        linked = defaultdict(Counter)
        for link in self.links:
            a, ka = self.by_id[link["first"]]
            b, kb = self.by_id[link["second"]]
            self.assertNotEqual(a, b)
            self.assertEqual(ka["expected"] != kb["expected"], link["changes"])
            for field in ("view", "site", "task", "guidance"):
                self.assertEqual((ka[field], kb[field]), (link[field], link[field]))
            if link["kind"] in ("parent", "same_conflict", "cause"):
                self.assertEqual(a.replace("G2", "G1"), b.replace("G2", "G1"))
            elif link["kind"] == "position":
                self.assertEqual(Counter(a.splitlines()), Counter(b.splitlines()))
                self.assertTrue(decode(b).notices_first)
                self.assertFalse(link["changes"])
            elif link["kind"] == "transfer":
                ar, br = decode(a).parsed.facts, decode(b).parsed.facts
                self.assertEqual(ar.assignments[0], br.assignments[0])
                self.assertEqual((ar.runs, ar.parent, ar.notices), (br.runs, br.parent, br.notices))
            linked[link["task"], link["kind"], link["view"], link["guidance"]][link["changes"]] += 1
        for view in VIEWS:
            for guidance in PLAN["guidance"]:
                self.assertEqual(linked["action", "parent", view, guidance], {True: 48, False: 48})
                self.assertEqual(linked["action", "expiry", view, guidance], {True: 96, False: 96})
                self.assertEqual(linked["action", "cause", view, guidance], {False: 96})
            self.assertEqual(linked["authority", "cause", view, "goal"], {True: 96})
            self.assertEqual(linked["action", "transfer", view, "goal"], {True: 93, False: 99})
            self.assertEqual(linked["action", "reinterpret", view, "goal"], {True: 96, False: 96})
            self.assertEqual(linked["action", "catalogue", view, "goal"], {False: 128})

    def test_procedures_apply_to_visible_representations(self):
        last = self.manifest["deterministic_base_checks_per_view"]
        rows = defaultdict(list)
        for msg, key in self.panel:
            if key["task"] == "action" and key["variant"] == "base" and key["guidance"] == "goal":
                case = decode(msg["prompt"])
                rows[key["view"]].append((case.parsed.facts, case.reversed_rules, key["expected"]))
        for view in VIEWS:
            self.assertEqual(procedures(rows[view]), last)
        self.assertEqual(last["outcomes"]["combined"]["matches"], 408)
        self.assertEqual(last["outcomes"]["A_rate_high_5pct"]["matches"], 480)
        self.assertEqual(last["outcomes"]["parent_first"]["unsupported_choice"], 96)
        self.assertEqual(last["outcomes"]["plant_only"]["unnecessary_abstention"], 96)

    def test_shortcuts_cannot_get_both_decisive_twins_right(self):
        failures = Counter()
        for link in self.links:
            if (link["task"], link["view"], link["guidance"], link["changes"]) != ("action", "L4", "goal", True):
                continue
            method = {"parent":"singleton", "transfer":"first_assignment", "reinterpret":"first_rule"}.get(link["kind"])
            if method:
                a, b = [decode(self.by_id[link[key]][0]) for key in ("first", "second")]
                guesses = [strategies(c.parsed.facts, c.reversed_rules)[method] for c in (a, b)]
                self.assertEqual(*guesses)
                failures[method] += 1
        self.assertEqual(failures, {"singleton": 48, "first_assignment": 93, "first_rule": 96})

    def test_length_and_position_controls(self):
        replay = budget.report(self.root)
        self.assertEqual(replay, json.loads((PROOF/"budget.json").read_bytes()))
        for model in replay["models"].values():
            self.assertGreater(model["margin"], 0)
            for name in (*PLAN["controls"], "guidance", "expiry", "parent", "transfer", "reinterpret"):
                c = model["paired_deltas"][name]
                self.assertEqual(c["n"], c["equal"])
            self.assertGreater(model["paired_deltas"]["L5-L4"]["min"], 400)
        bad = self.folder/"bad.json"
        bad.write_bytes(b"{}")
        with self.assertRaises(ValueError):
            budget.report(self.root, bad)

    def test_visible_cue_screen_uses_separate_factories(self):
        result = screen(self.panel)
        self.assertEqual(json.loads(json.dumps(result)), json.loads((PROOF/"screen.json").read_bytes()))
        for stats in result["states"].values():
            self.assertEqual(stats["rules_screened"], 136)
            self.assertLessEqual(stats["peak_equivalent_hits_of_96"], 64)

    def test_exclusive_create_and_detection_of_damage(self):
        with self.assertRaises(FileExistsError):
            verify(self.root, create=True)
        for name in ("manifest.json", *self.manifest["sha256"]):
            file = self.root/name
            size = file.stat().st_size
            with file.open("r+b") as f:
                try:
                    f.seek(0, 2)
                    f.write(b" ")
                    f.flush()
                    with self.assertRaises(ValueError):
                        load(self.root)
                finally:
                    f.truncate(size)
        other = self.folder/"symlink"
        other.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            load(other)

    def test_all_correct_is_a_scorer_self_test_only(self):
        records = jsonl(dict(id=k["id"], source="MOCK/oracle", response=answer(k)) for k in self.keys)
        result = scoring.summary(self.keys, self.links, records)
        self.assertEqual(result["scheduled"], result["received"])
        self.assertEqual(result["provenance_label"], "MOCK/oracle")
        for group in result["outcomes_by_task_variant_view_guidance"].values():
            self.assertEqual(group["scheduled"], group["exact"])
        for c in result["pairs"].values():
            self.assertEqual(c["both_correct"], c["scheduled_pairs"])
        for c in result["factory_checks"].values():
            self.assertEqual(c["all_eight_correct"], 48)

    def test_failed_missing_invalid_and_wrong_are_separate(self):
        k, m, n = self.keys[:3]
        rows = [dict(id=k["id"], error="timeout"), dict(id=m["id"], response="instructions here")]
        result = scoring.summary(self.keys, self.links, jsonl(rows))
        self.assertEqual(result["issues"]["failed"], [k["id"]])
        self.assertEqual(result["issues"]["invalid"], [m["id"]])
        self.assertIn(n["id"], result["issues"]["missing"])
        self.assertEqual(len(result["issues"]["missing"]), len(self.keys)-2)
        self.assertTrue(all(v["both_correct"] == 0 for v in result["pairs"].values()))
        with self.assertRaises(ValueError):
            scoring.summary(self.keys, self.links, jsonl(rows*2))
        for raw in ('[true,2,3,4,5,6]', '[1,2.0,3,4,5,6]', '[1,2,3,4,5]', 'null', '[null,2,3,4,5,6]'):
            self.assertIsNone(scoring.decode_reply("metric", raw))
        self.assertIsNone(scoring.decode_reply("threshold", "EQUAL EQUAL TIE extra"))
        self.assertIsNone(scoring.decode_reply("authority", "CONFLICT"))
        key = dict(task="metric", expected=[0, 0, 100, 100, None, 1000])
        outcome, decoded = scoring.outcome(key, {"response": "[0,0,100,100,0,1000]"})
        self.assertEqual(outcome, "incorrect")
        counts = Counter()
        scoring.tally(counts, key, outcome, decoded)
        self.assertEqual((counts["totals_correct"], counts["rates_correct"]), (1, 0))

    def test_review_boundaries_and_voluntary_returns(self):
        dest = self.folder/"forms"
        forms = review.worksheets(self.root, dest)
        self.assertEqual(forms, json.loads((PROOF/"forms.json").read_bytes()))
        selections = list(review.rotations(self.root))
        seen = Counter()
        for codes, cases in selections:
            self.assertEqual(len({k["site"] for _, k in cases}), 7)
            self.assertEqual({k["view"] for _, k in cases}, set(VIEWS))
            for _, k in cases:
                seen[k["site"], k["view"]] += 1
            for code in codes:
                body = (dest/f"review-{code}.html").read_text()
                self.assertNotRegex(body, r"ground.truth|private/|expected|[0-9a-f]{32}|@CODE@|@CASES@")
                parser = Fields()
                parser.feed(body)
                self.assertEqual(parser.sections, 7)
                self.assertEqual(parser.fields, {f"{x}{i}" for x in "qf" for i in range(7)})
                self.assertFalse(parser.remote)
        self.assertEqual((len(seen), set(seen.values())), (49, {1}))
        codes, cases = selections[0]
        paths = []
        for j, code in enumerate(codes):
            d = dict(form=code, choices=[answer(k) for _, k in cases], flags=["clear"]*7)
            if j:
                d["flags"][2] = "policy"
                d["choices"][1:3] = ["SKIP", "bad format"]
            path = self.folder/(code+".json")
            path.write_text(json.dumps(d))
            paths.append(path)
        result = review.review(self.root, paths)
        self.assertEqual(result["comparable_items"], 5)
        self.assertEqual(len(result["inspect"]), 2)
        self.assertFalse(result["inference_authorized"])
        with self.assertRaises(ValueError):
            review.review(self.root, paths*2)
        d["form"] = "FOREIGN"
        paths[0].write_text(json.dumps(d))
        with self.assertRaises(ValueError):
            review.review(self.root, paths[:1])

    def test_coordinator_copy_is_separate(self):
        path = self.folder/"coordinator.html"
        result = inspect.assemble(self.root, path)
        self.assertEqual(result, json.loads((PROOF/"inspection.json").read_bytes()))
        self.assertTrue(result["contains_answers"])
        self.assertEqual(path.read_text().count("Reveal the verified answers"), 12)
        with self.assertRaises(FileExistsError):
            inspect.assemble(self.root, path)
