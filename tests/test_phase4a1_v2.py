"""Regression gates for the revised, exposed Phase 4A.1 development instrument."""

import json
import re
import unittest
from collections import Counter, defaultdict
from dataclasses import replace
from html import unescape
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from readiness_bench.artifacts import json_bytes, jsonl
from readiness_bench.phase4a1 import budget, panel as previous, review as forms, scoring
from readiness_bench.phase4a1.reference import check
from readiness_bench.phase4a1.surface import screen
from readiness_bench.phase4a1.text import decode as old_decode
from readiness_bench.phase4a1.v2 import guards, review
from readiness_bench.phase4a1.v2.cases import isolated
from readiness_bench.phase4a1.v2.generate import OTHER, PLAN, ROOT, VIEWS, decode
from readiness_bench.phase4a1.v2.panel import PROOF, coverage, load, verify


class RevisionTests(unittest.TestCase):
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

    def proof(self, name, actual):
        self.assertEqual(json_bytes(actual, pretty=True), (PROOF/name).read_bytes())

    def test_4a1b_reproduces_the_review_shortcut_and_sync_counterexample(self):
        from readiness_bench.phase4a1b.guards import predecessor
        from readiness_bench.phase4a1b.stopping import match
        prior = predecessor(self.root)
        match("predecessor.json", prior)
        self.assertEqual(prior["observed"], prior["reproduced"])
        self.assertEqual(prior["synchronized_renewals"], {"attempted": 34, "wrong_line": 17})

    def test_isolation_and_version_specific_validation(self):
        self.proof("manifest.json", self.manifest)
        self.assertEqual((len(self.panel), len(self.links)), (61320, 51744))
        self.assertEqual(self.manifest["models_invoked"], 0)
        self.assertEqual(len({p["prompt"] for p, _ in self.panel}), len(self.panel))
        for p, k in self.panel:
            self.assertEqual(set(p), {"id", "prompt"})
            self.assertEqual(p["id"], k["id"])
            self.assertNotRegex(p["prompt"], r"phase4a|ground.truth|[0-9a-f]{32}|expected|factory [0-9]")
        with self.assertRaises(FileExistsError):
            verify(self.root, create=True)
        with self.assertRaises(ValueError):
            previous.load(self.root)
        with self.assertRaises(ValueError):
            previous.pinned((previous.PROOF/"manifest.json").read_bytes(), ROOT)
        # Reuse an existing grammar without loosening the frozen day-20 contract.
        text = next(p["prompt"] for p, k in self.panel if k["variant"] == "base")
        with self.assertRaises(ValueError):
            old_decode(text)
        with self.assertRaises(ValueError):
            replace(decode(text).parsed.facts, report=16).validate()
        file = self.root/previous.LINKS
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

    def test_calendar_and_independent_physical_allocations(self):
        raw = (self.root/"private/physical.jsonl").read_bytes()
        sources = {r["site"]: r for r in map(json.loads, raw.splitlines())}
        dates, anchors, splits, overlap, deliveries = Counter(), Counter(), Counter(), Counter(), Counter()
        for p, k in self.panel:
            if (k["view"], k["guidance"], k["task"], k["state"]) != ("L5", "goal", "action", "group_all"):
                continue
            if k["variant"] not in ("base", "transfer", "meter_ids"):
                continue
            f = decode(p["prompt"]).parsed.facts
            row = sources[k["site"]]
            lines = row["exchanged_lines"] if k["variant"] == "meter_ids" else [
                e["line" if k["variant"] == "base" else "delayed_line"] for e in row["events"]]
            deliveries[k["variant"]] += 1
            for r, line in zip(f.runs, lines, strict=True):
                matches = [a.line for a in f.assignments if a.meter == r.meter and a.start <= r.day < a.end]
                self.assertEqual(matches, [line])
            if k["variant"] != "base":
                continue
            dates[f.report] += 1
            moves = {a.meter: a.start for a in f.assignments if a.start > 1}
            splits[sum(r.meter == "M7" for r in f.runs)] += 1
            anchors[sum(guards.latest(f.runs, m) == day for m, day in moves.items())] += 1
            overlap[bool({r.day for r in f.runs}.intersection(moves.values()))] += 1
            self.assertEqual(len({r.day for r in f.runs}), 6)
        self.assertEqual(deliveries, {"base": 96, "transfer": 96, "meter_ids": 96})
        self.assertEqual(dates, {17: 32, 18: 32, 19: 32})
        self.assertEqual(anchors[0], 74)
        self.assertEqual(overlap, {True: 24, False: 72})
        self.assertEqual(set(splits), set(range(1, 6)))

    def test_minimal_meter_notice_and_report_interventions_every_rendering(self):
        seen = defaultdict(Counter)
        for link in self.links:
            kind = link["kind"]
            if kind not in PLAN["extra_contrasts"]:
                continue
            a, ka = self.by_id[link["first"]]
            b, kb = self.by_id[link["second"]]
            self.assertEqual(ka["expected"] != kb["expected"], link["changes"])
            for field in ("task", "guidance", "view", "site", "state"):
                self.assertEqual(ka[field], kb[field])
            x, y = decode(a).parsed.facts, decode(b).parsed.facts
            if kind == "meter_ids":
                # Strip meters only from T rows, retaining all run meter IDs.
                mask = lambda text: re.sub(r"(?m)^(T\d+ [^\n]*?)\bM[78]\b", r"\1M", text)
                self.assertEqual(mask(a), mask(b))
                self.assertEqual(replace(x, assignments=tuple(
                    t._replace(meter=OTHER[t.meter]) for t in x.assignments)), y)
                self.assertEqual(ka["authority"], kb["authority"])
            elif kind == "report_day":
                self.assertEqual(replace(x, report=x.report+1), y)
                self.assertEqual(sum((n.start <= x.report < n.end) != (n.start <= y.report < n.end)
                                     for n in x.notices), 1)
            else:
                [(old, new)] = [(i, j) for i, j in zip(x.notices, y.notices, strict=True) if i != j]
                self.assertEqual((old.start, new.start), (x.report, x.report+1))
                self.assertEqual(old._replace(start=new.start), new)
                self.assertEqual(replace(x, notices=y.notices), y)
                self.assertEqual(old.scope, "P1" if kind == "start_local" else x.parent)
                self.assertEqual(ka["authority"] == kb["authority"], kind == "start_duplicate")
                if kind == "start_sole":
                    self.assertEqual(check(y).authority, "MISSING")
                if kind == "start_opposing":
                    self.assertEqual(check(x).authority, "GROUP_CONFLICT")
            seen[link["task"], link["view"], link["guidance"], kind][link["changes"]] += 1
        for view in VIEWS:
            for guidance in PLAN["guidance"]:
                c = lambda kind: seen["action", view, guidance, kind]
                self.assertEqual(c("meter_ids"), {True: 512, False: 256})
                self.assertEqual(c("start_sole"), {True: 32, False: 32})
                self.assertEqual(c("start_opposing"), {True: 32, False: 32})
                self.assertEqual(c("start_duplicate"), {False: 64})
                self.assertEqual(c("start_local"), {True: 48, False: 48})
                self.assertEqual(c("report_day"), {True: 48, False: 48})
            self.assertEqual(seen["metric", view, "goal", "meter_ids"], {True: 384})
        with self.assertRaises(ValueError):
            coverage([l for l in self.links if l["kind"] != "start_opposing"])
        with self.assertRaises(ValueError):
            isolated("meter_ids", "M7 M8 M7 M8 10", "M8 M7 M8 M7 11", 17)
        with self.assertRaises(ValueError):
            isolated("start_local", "17 19", "18 20", 17)

    def test_all_known_faults_have_decisive_witnesses(self):
        report = guards.audit(self.panel, self.links)
        self.proof("guards.json", report)
        residual = report["assignment_ids_from_one_id_and_periods"]
        self.assertEqual(residual["base"], {"reconstructed": 96})
        self.assertEqual(residual["meter_ids"], {"reconstructed": 96})
        self.assertEqual(residual["transfer"], {"reconstructed": 79, "ambiguous": 17})
        counts = report["per_view_per_guidance"]
        faulty = set(report["base_action_outcomes_one_view"]) - {"correct"}
        self.assertEqual(faulty, {label.split(".")[2] for label in counts if label.endswith(".changed")})
        for label, c in counts.items():
            task, kind, method, sensitivity = label.split(".")
            if sensitivity == "changed":
                self.assertLess(c["both_correct"], c["pairs"])
                with self.assertRaises(ValueError):
                    guards.enforce(task, kind, method, True, dict(c, both_correct=c["pairs"]))
        self.assertEqual(counts["action.meter_ids.calendar.changed"]["both_correct"], 0)
        self.assertEqual(counts["action.meter_ids.calendar.stable"]["both_correct"], 256)
        self.assertEqual(counts["action.start_sole.end_only.changed"]["unsupported_choice"], 32)
        self.assertEqual(counts["action.start_opposing.end_only.changed"]["unnecessary_abstention"], 32)
        self.assertEqual(counts["action.start_local.end_only.changed"]["wrong_choice"], 48)

    def test_cue_screen_and_tokenizer_receipts(self):
        self.proof("screen.json", screen(self.panel, decoder=decode, additional=guards.temporal_features))
        report = budget.report(self.root, PROOF/"receipts.json", pins=ROOT, extras=PLAN["extra_contrasts"])
        self.proof("budget.json", report)
        for record in report["models"].values():
            self.assertGreater(record["margin"], 0)
            for name in (*PLAN["extra_contrasts"], "guidance", "additional_guidance", "probe_pairs"):
                deltas = record["paired_deltas"][name]
                self.assertEqual(deltas["n"], deltas["equal"])
        with self.assertRaises(ValueError):
            budget.report(self.root, previous.PROOF/"receipts.json", pins=ROOT)

    def test_inspection_display_round_trips_and_fails_closed_on_python_none(self):
        page = self.folder/"inspect.html"
        receipt = review.assemble(self.root, page)
        self.proof("inspection.json", receipt)
        body = page.read_text()
        self.assertNotIn("None", body)
        self.assertIn("[0, 0, 200, 200, null, 1000]", body)
        self.assertNotRegex(body, r"(?i)<script|(?:href|src)=")
        expected = {p["prompt"]: k for p, k in self.panel}
        answers = list(map(unescape, re.findall(r"<b>(.*?)</b>", body)))
        texts = [unescape(re.sub("</?mark>", "", t)) for t in re.findall(r"<pre>(.*?)</pre>", body, re.S)]
        self.assertEqual((len(set(texts)), len({expected[t]["site"] for t in texts})), (48, 24))
        for text, answer in zip(texts, answers, strict=True):
            k = expected[text]
            self.assertEqual(scoring.decode_reply(k["task"], answer), k["expected"])
        bad = self.folder/"bad.html"
        with patch.object(review, "wire", str), self.assertRaises(ValueError):
            review.assemble(self.root, bad)
        self.assertFalse(bad.exists())

    def test_blind_forms_are_separate_and_version_bound(self):
        folder = self.folder/"blind"
        self.proof("forms.json", forms.worksheets(self.root, folder, **review.OPTIONS))
        selections = list(forms.rotations(self.root, **review.OPTIONS))
        seen = Counter()
        for codes, cases in selections:
            self.assertEqual({k["view"] for _, k in cases}, set(VIEWS))
            for p, k in cases:
                seen[k["site"], k["view"]] += 1
                self.assertNotIn(k["site"], {e[0] for e in (*review.EXAMPLES, *review.BOUNDARIES)})
            for code in codes:
                body = (folder/f"review-{code}.html").read_text()
                self.assertNotRegex(body, r"ground.truth|private/|expected|[0-9a-f]{32}|@CODE@|@CASES@")
        self.assertEqual((len(seen), set(seen.values())), (49, {1}))
        path = self.folder/"old.json"
        old = next(iter(json.loads((previous.PROOF/"forms.json").read_bytes())["pairs"][0]))
        path.write_bytes(json_bytes(dict(form=old[7:-5], choices=["SKIP"]*7, flags=["clear"]*7)))
        with self.assertRaises(ValueError):
            forms.review(self.root, [path], **review.OPTIONS)

    def test_joint_scoring_counts_sites_and_retains_failures(self):
        records = [dict(id=k["id"], source="MOCK/oracle", response=review.wire(k["expected"])) for k in self.keys]
        report = scoring.summary(self.keys, self.links, jsonl(records), detail=True)
        self.assertEqual(report["scheduled"], report["received"])
        for c in report["pairs"].values():
            self.assertEqual(c["scheduled_pairs"], c["both_correct"])
            self.assertEqual(c["factories"], c["factories_all_pairs_correct"])
        label = "action.L5.steps.start_sole.changed"
        self.assertEqual(report["pairs"][label]["factories"], 16)
        links = [l for l in self.links if (l["kind"], l["task"], l["changes"], l["view"], l["guidance"])
                 == ("start_sole", "action", True, "L5", "steps")]
        rows = [dict(id=links[0]["second"], response="B"), dict(id=links[1]["second"], response="None"),
                dict(id=links[2]["second"], error="timeout"), dict(id=links[3]["first"], response="INSUFFICIENT")]
        c = scoring.summary(self.keys, self.links, jsonl(rows), detail=True)["pairs"][label]
        self.assertEqual((c["both_correct"], c["first_unnecessary_abstention"], c["second_unsupported_choice"],
                          c["second_invalid"], c["second_failed"], c["second_missing"]), (0, 1, 1, 1, 1, 29))
        with self.assertRaises(ValueError):
            scoring.summary(self.keys, [dict(links[0], guidance="goal")], b"", detail=True)
