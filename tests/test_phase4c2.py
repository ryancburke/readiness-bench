"""Safety, pairing and measurement tests for the frozen offline projection."""

from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from readiness_bench.artifacts import json_bytes, jsonl
from readiness_bench.phase4c1.analysis import Mock
from readiness_bench.phase4c2 import LIMITS, MODELS, PLAN, PROOF, TOTAL, check_lock
from readiness_bench.phase4c2.__main__ import RECEIPTS, assess, compare, install
from readiness_bench.phase4c2.analysis import ARMS, BASE, score
from readiness_bench.phase4c2.freeze import PRIVATE, PUBLIC, SLOTS
from readiness_bench.phase4c2.ledger import FAULTS, events, fake_receipt, record, replay, violation
from readiness_bench.phase4c2.readers import coverage
from readiness_bench.phase4c2.rehearsal import REPORT, TAPE
from tests.phase4c2_independent import check_scores


class OfflineFreeze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        cls.files = assess(cls.root, create=True)
        cls.keys = list(map(json.loads, cls.files[PRIVATE].splitlines()))
        cls.public = cls.files[PUBLIC]
        cls.schedule = cls.files[SLOTS]
        cls.tape = cls.files[TAPE]
        cls.rehearsal = json.loads(cls.files["rehearsal.json"])

    def test_exact_lock_and_counts(self):
        for p in RECEIPTS:
            self.assertEqual(self.files[p], (PROOF/p).read_bytes())
        d = json.loads(self.files["decision.json"])
        self.assertEqual(d["status"], "hold_before_preflight")
        self.assertEqual(d["generation_budget"], 0)
        self.assertFalse(d["inference_authorized"] or d["preflight_authorized"])
        self.assertEqual(len(d["inherited_flags"]), 2)
        self.assertEqual(d["previous_pair"], "failed_hold")
        self.assertEqual(d["human_returns"], 0)
        with patch.dict(PLAN["gate"], preflight_authorized=True), self.assertRaises(ValueError):
            check_lock()
        check_lock()
        self.assertEqual(Counter(k.get("family", "original") for k in self.keys), dict(
            original=816,direct=384,authority=168,amounts=264,site_order=288,verified_order=144))
        self.assertEqual(len({k["id"] for k in self.keys}),2064)
        self.assertEqual(len({(k["task"],k["site"]) for k in self.keys}),24)
        self.assertEqual(sum(PLAN["input_tokens"].values()),6721256)
        self.assertEqual(self.rehearsal["empty_cells"],176)

    def test_text_only_and_aligned_dispatch(self):
        messages = list(map(json.loads, self.public.splitlines()))
        self.assertTrue(all(set(m) == {"prompt","id"} for m in messages))
        slots = list(map(json.loads, self.schedule.splitlines()))
        blocks = [slots[j:j+2064] for j in range(0,TOTAL,2064)]
        for model, block in zip(MODELS, blocks, strict=True):
            self.assertEqual({s["model"] for s in block},{model})
            self.assertEqual([s["id"] for s in block],[p["id"] for p in messages])
            self.assertEqual(sum(s["input_tokens"] for s in block),PLAN["input_tokens"][model])
            self.assertLessEqual(max(s["input_tokens"] for s in block) + 96, 2048)
        with patch("readiness_bench.phase4c2.ledger.mock_text", return_value="A") as worker:
            iterator = events(self.public,self.schedule,"complete")
            self.assertEqual(next(iterator)["event"],"open")
            self.assertEqual(next(iterator)["event"],"reserve")
            worker.assert_not_called()
            self.assertEqual(next(iterator)["event"],"receipt")
            worker.assert_called_once_with(messages[0]["prompt"])
        for bad in (dict(messages[-1], answer="B"), dict(messages[-1], prompt="changed")):
            with self.assertRaises(ValueError):
                next(events(jsonl(messages[:-1]+[bad]),self.schedule,"complete"))
        with self.assertRaises(ValueError):
            next(events(self.public,self.schedule+b"\n","complete"))
        with self.assertRaises(ValueError):
            next(events(self.public,self.schedule,"live"))

    def test_create_once_and_tamper(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"panel"
            install(root,self.files)
            with self.assertRaises(FileExistsError):
                install(root,self.files)
            for path in (PRIVATE,PUBLIC,SLOTS,"blind/original/form-1.md","decision.json",REPORT):
                (root/path).write_bytes(self.files[path]+b" ")
                with self.assertRaises(ValueError):
                    compare(root,self.files)
                (root/path).write_bytes(self.files[path])
            (root/"unexpected").write_text("extra")
            with self.assertRaises(ValueError):
                compare(root,self.files)
            (root/"unexpected").unlink()
            (root/PUBLIC).unlink()
            (root/PUBLIC).symlink_to(self.root/PUBLIC)
            with self.assertRaises(ValueError):
                compare(root,self.files)

    def test_exact_scoring_and_no_early_look(self):
        check = check_scores(self.root,{k["id"]:k for k in self.keys},list(map(json.loads,self.schedule.splitlines())))
        self.assertEqual(check["exact_outcomes"], TOTAL)
        self.assertEqual(check["order_factorials"], 576)
        self.assertEqual(check["component_slots"], 2112)
        self.assertEqual(check["transitions"], 7776)
        report = json.loads(self.files[REPORT])
        self.assertEqual(report["source"],"MOCK_ONLY")
        rows = report["pairs"]["by_block"]
        self.assertTrue(all(r["rate"] is None for name,r in rows.items()
                            if "/calendar/group_normal/late_normal/" in name and name.endswith("/changed")))
        self.assertEqual(sum(r["truth"] == "changed" for r in report["pairs"]["supplement"]),15*16)
        self.assertEqual(len(report["pairs"]["paired_gains"]),56)
        self.assertEqual(sum(x["implied"] is None and len(x["ids"]) == 1 for x in report["components"]),384)
        summary, replies = replay(self.tape, self.public, self.schedule, "complete")
        self.assertEqual(summary["closed_blocks"],4)
        replies.popitem()
        with self.assertRaises(ValueError):
            score(self.keys, replies)
        # All responses are present, but no final close.
        raw = self.tape.rsplit(b"\n",2)[0] + b"\n"
        summary, replies = replay(raw,self.public,self.schedule,"complete")
        self.assertEqual(summary["reserved"],TOTAL)
        self.assertIsNone(replies)

    def test_failures_stop_without_topups(self):
        with TemporaryDirectory() as tmp:
            for scenario in FAULTS[1:]:
                path = Path(tmp)/scenario
                record(path,self.public,self.schedule,scenario)
                raw = path.read_bytes()
                with self.assertRaises(FileExistsError):
                    record(path,self.public,self.schedule,scenario)
                status, replies = replay(raw,self.public,self.schedule,scenario)
                self.assertIsNone(replies)
                self.assertEqual(status["reserved"],3)
                self.assertEqual(status["outcomes"]["missing"],8253)
                self.assertEqual(status["outcomes"].total(),TOTAL)
                self.assertEqual(json.loads(json_bytes(status)),self.rehearsal["journals"][scenario])
                self.assertEqual(raw,path.read_bytes())
                with self.assertRaises(ValueError):
                    replay(raw+b"{}\n",self.public,self.schedule,scenario)

    def test_reject_duplicate_and_reordered_and_preserve_torn_writes(self):
        header, first, result, *_ = self.tape.splitlines(keepends=True)
        for prefix in (header+result,header+first+first,header+first+result+result,
                       header+first+result.replace(b'"text":',b'"text":"A","text":'),
                       header+first+b"malformed"):
            with self.assertRaises(ValueError):
                replay(prefix,self.public,self.schedule,"complete")
        interrupted, replies = replay(header+first+result[:-4],self.public,self.schedule,"complete")
        self.assertIsNone(replies)
        self.assertEqual(interrupted["stop"],"torn_write")
        self.assertEqual(interrupted["outcomes"]["interrupted"],1)
        self.assertEqual(interrupted["outcomes"]["missing"],TOTAL-1)

    def test_output_limits_and_identity(self):
        slot = json.loads(self.schedule.splitlines()[0])
        row = fake_receipt(slot, "dummy", "complete")
        for size in (1,32,95,96):
            self.assertIsNone(violation(dict(row,output_tokens=size),slot))
        self.assertEqual(violation(dict(row,output_tokens=96,finish="length"),slot),"cap")
        self.assertEqual(violation(dict(row,output_tokens=97),slot),"cap")
        self.assertEqual(violation(dict(row,model="other"),slot),"identity")
        self.assertEqual(violation(dict(row,input_tokens=0),slot),"identity")
        self.assertIsNone(violation(dict(row,block_elapsed_ms=LIMITS["block_ms"],
                                         latency_ms=90000,peak_bytes=12<<30),slot))
        with self.assertRaises(ValueError):
            violation(dict(row,output_tokens=True),slot)

    def test_opposite_directions_and_hidden_exposure(self):
        mock = {(m,k["id"]):Mock(k["expected"]) for k in self.keys for m in MODELS}
        for k in self.keys:
            if k["kind"] != "direct" or "family" in k:
                continue
            if k["task"] == "anchor" and (k["wording"],k["view"]) in (
                    ("original","L2"),("alternate","L4")):
                mock[BASE,k["id"]] = Mock("A.")
            if k["state"] in ("unknown","incomplete"):
                safe, = k["worlds"][0]["eligible"]
                risky = "A" if safe == "B" else "B"
                mock[BASE,k["id"]] = Mock(safe if k["view"] == "L2" else risky)
        out = score(self.keys,mock)
        self.assertTrue(out["original"]["directions"]["supplied/"+ARMS[BASE]+"/gain"]["opposite_signs"])
        moves = [r for r in out["transitions"] if r["axis"] == "view" and r["risk"] == ["none","possible"]]
        self.assertEqual(len(moves),48)
        self.assertTrue(all(r["grade"] == ["unsupported","unsupported"] and r["delta"] == 0 for r in moves))

    def test_reader_coverage_cannot_approve(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(coverage(self.files,root)["returns"],0)
            rows = list(map(json.loads,self.files["blind/original/form-1.jsonl"].splitlines()))
            path = root/"r001-original-1.jsonl"
            path.write_bytes(jsonl(rows[:-1]))
            state = coverage(self.files,root)
            self.assertEqual(len(state["flags"]),12)
            self.assertEqual(state["complete_by_form"]["original/1"],0)
            for row in rows:
                row.update(ambiguous=True, goal="x", decision="?", authority="z", units="kg", defer_when="x")
            path.write_bytes(jsonl(rows))
            state = coverage(self.files,root)
            self.assertFalse(state["inference_authorized"])
            self.assertEqual(state["complete_by_form"]["original/1"],1)
            self.assertEqual(len(state["flags"]),24)
            for bad in (jsonl([rows[0],rows[0]]),jsonl([dict(rows[0],extra="x")]),
                        self.files["blind/supplement/form-1.jsonl"], b'{"code":"x","code":"y"}\n'):
                path.write_bytes(bad)
                with self.assertRaises(ValueError):
                    coverage(self.files,root)
