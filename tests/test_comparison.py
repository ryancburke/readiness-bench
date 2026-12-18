"""No inference. Test frozen evidence, scoring, paired contrasts and dispatch constraints."""

import io
import json
import shutil
import unittest
from collections import Counter
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.analysis import compare, observations, panel_report
from readiness_bench.comparison.archive import audit, export, report
from readiness_bench.comparison.dispatch import MOCK, replay, run
from readiness_bench.comparison.panel import BLOCKS, create, public, verify_panel
from readiness_bench.comparison.sites import EXTRA, FLIP, ORDERS, cases, join, verify
from readiness_bench.comparison.views import decode
from readiness_bench.experiment.pilot import sha


class Fake:
    def __init__(self):
        self.sent = []
        self.failure = None

    def request(self, message, timeout):
        op, text, *caps = message
        info = dict(prompt_sha256=sha(text.encode()), chat_sha256="b"*64,
                    tokens_sha256="c"*64, input_tokens=200)
        if op == "encode":
            return info
        self.sent.append((text, caps))
        if self.failure and len(self.sent) == 2:
            raise self.failure()
        return dict(text="A", input=info, output_tokens=2, finish="stop", peak_bytes=1024)


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        create(cls.root)
        cls.keys = list(map(json.loads, (cls.root / "private/key.jsonl").read_bytes().splitlines()))
        cls.texts = public(cls.root, "4b")

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name) / "ledger"
        self.engine = Fake()
        self.public = Path(temp.name) / "public"
        self.public.mkdir()
        for name in ("panel.jsonl", "interface.jsonl"):
            shutil.copyfile(self.root / name, self.public / name)

    def test_schedule_and_counterbalance(self):
        self.assertEqual(self.texts, public(self.root, "14b"))
        self.assertEqual(sum(BLOCKS.values()), 648)
        self.assertEqual(len(self.texts), 288)
        for view in ("R0", "R1", "R2", "R3"):
            for arm in ("base", "steps"):
                rows = [k for k in self.keys if k["view"] == view and k["variant"] == arm]
                self.assertEqual(Counter(k["order"] for k in rows), dict.fromkeys(ORDERS, 4))
                self.assertEqual(Counter(k["expected"] for k in rows), {"A": 12, "B": 12})
                self.assertEqual(Counter(k["first"] for k in rows), {"A": 12, "B": 12})
                self.assertEqual(sum(k["expected"] == k["first"] for k in rows), 12)
                for target in ("I", None):
                    self.assertEqual(Counter(k["order"].index(target or k["expected"]) for k in rows),
                                     {0: 8, 1: 8, 2: 8})

    def test_factual_permutations_and_hidden_cases(self):
        paired = {(k["site"], k["view"], k["variant"]): (k, r["prompt"])
                  for k, r in zip(self.keys, self.texts, strict=True)}
        for slot in EXTRA:
            for view in ("R0", "R2"):
                k, base = paired[slot, view, "base"]
                m, names = paired[slot, view, "entity"]
                _, sequence = paired[slot, view, "evidence"]
                _, options = paired[slot, view, "options"]
                self.assertEqual(k["expected"], FLIP[m["expected"]])
                self.assertEqual(base.rsplit("\n", 1)[0], options.rsplit("\n", 1)[0])
                self.assertNotEqual(base, options)
                a, b, e = map(decode, (base, names, sequence))
                self.assertEqual(a.runs, b.runs)
                self.assertEqual(a.readings, b.readings)
                self.assertEqual(a.assignments[2:] + a.assignments[:2], e.assignments)
                self.assertEqual(join(a), join(e))
                self.assertEqual([r._replace(line=FLIP[r.line]) for r in join(a)], list(join(b)))
        for s in ("stable", "reversal"):
            keys = [k for k in self.keys if k["stratum"] == s and k["variant"] == "hidden"
                    and k["view"] == "R0"]
            self.assertEqual(Counter(k["order"] for k in keys), dict.fromkeys(ORDERS, 2))
            self.assertEqual(sum(k["expected"] == "INSUFFICIENT" for k in keys), 12 if s == "reversal" else 0)

    def test_dates_and_alternative_worlds(self):
        rows = cases()
        self.assertEqual(len([s for s in rows if s.slot in EXTRA]), 8)
        self.assertEqual(len({(s.stratum, s.main.rule, s.band) for s in rows if s.slot in EXTRA}), 8)
        for s in rows:
            self.assertIsNone(s.hidden.rule)
            self.assertEqual(s.main.runs, s.hidden.runs)
            self.assertEqual(s.main.readings, s.hidden.readings)
            labels = {verify(replace(s.hidden, rule=r)) for r in ("all", "exclude")}
            self.assertEqual(verify(s.hidden), "INSUFFICIENT" if len(labels) == 2 else next(iter(labels)))
        site = rows[0].main
        with self.assertRaises(ValueError):
            join(replace(site, assignments=site.assignments[:2]))

    def dispatch(self, block="4b"):
        with redirect_stdout(io.StringIO()):
            run(self.public, block, self.directory, self.engine, {})

    def test_public_only_and_constant_answers(self):
        self.dispatch()
        self.assertEqual(self.engine.sent, [(c["prompt"], []) for c in self.texts])
        with self.assertRaises(FileExistsError):
            self.dispatch()
        recording = replay(self.public, "4b", self.directory)
        path = self.directory.parent / "export"
        r = export(self.root, "4b", path, recording)
        self.assertEqual(r["source"], MOCK)
        self.assertEqual(r["cells"]["R0_base"]["correct"], 12)
        self.assertEqual(r["hidden"]["R2_reversal"]["outcomes"], {"unsupported_choice": 12})
        self.assertEqual(r["presentation_changes"]["R2_entity"]["same_physical_choice"], 0)
        self.assertEqual(r["presentation_changes"]["R2_options"]["same_physical_choice"], 8)
        with self.assertRaises(ValueError):
            audit(self.root, "4b", path)

    def test_injected_paired_gain(self):
        self.dispatch()
        _, rows, _ = replay(self.public, "4b", self.directory)
        large = observations(self.root, rows)
        for r, k in zip(rows, self.keys, strict=True):
            if k["view"] == "R2":
                r["raw"]["response"]["text"] = k["expected"]
        small = observations(self.root, rows)
        self.assertEqual(panel_report(small)["preparation_pairs"]["gain"], 12)
        stats = compare(small, large)["contrasts_pp"]
        self.assertEqual(stats["preparation_4b_minus_14b"]["estimate"], 50)
        self.assertEqual(stats["14b_R0_minus_4b_R2"]["estimate"], -50)
        self.assertEqual(stats["guidance_4b_minus_14b"]["estimate"], 0)
        with self.assertRaises(ValueError):
            observations(self.root, rows[::-1])

    def test_interface_uses_original_caps(self):
        self.dispatch("interface")
        self.assertEqual(Counter(c[0] for _, c in self.engine.sent), {32: 48, 128: 24})
        r = report(self.root, "interface", *replay(self.public, "interface", self.directory))
        self.assertFalse(r["last_32_pass"])
        self.assertEqual(r["swap"]["decisive"]["consistent"], 0)

    def test_interruption_and_no_retry(self):
        self.engine.failure = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.dispatch("14b")
        r = report(self.root, "14b", *replay(self.public, "14b", self.directory))
        self.assertEqual(r["usage"]["states"], {"completed": 1, "interrupted": 1, "missing": 286})
        self.assertEqual(len(self.engine.sent), 2)
        with self.assertRaises(FileExistsError):
            self.dispatch("14b")

    def test_schedule_change_stops_dispatch(self):
        with (self.public / "panel.jsonl").open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            self.dispatch()
        self.assertFalse(self.engine.sent)
        self.assertFalse(self.directory.exists())
        self.assertEqual(verify_panel(self.root)["sites"], 24)
