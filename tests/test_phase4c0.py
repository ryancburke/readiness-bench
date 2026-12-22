"""Offline panel verification, synthetic runner checks and boundary tests."""

import io
import json
import re
import shutil
import unittest
from collections import Counter
from contextlib import redirect_stdout
from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from readiness_bench.experiment.pilot import sha
from readiness_bench.phase3g.panel import source
from readiness_bench.phase4c0.analysis import compare, observations, score
from readiness_bench.phase4c0.archive import audit, record
from readiness_bench.phase4c0.dispatch import LOCAL, MOCK, check, replay, run, validate
from readiness_bench.phase4c0.panel import MODELS, PRIVATE, PUBLIC, pin, public, verify_panel
from readiness_bench.artifacts import json_bytes
from readiness_bench.phase4c0.runtime import provenance, version_map, verify
from readiness_bench.phase4c0.panel import SEED, TABLES
from readiness_bench.phase4b1 import panel as previous
from readiness_bench.phase4b import panel as earlier
from tests.phase4b1_independent import parse, schedule
from tests.test_comparison import Fake


class CalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.folder = Path(temp.name)
        cls.root, cls.inputs = cls.folder / "pilot", cls.folder / "inputs"
        cls.inputs.mkdir()
        verify_panel(cls.root, create=True)
        shutil.copy(cls.root / PUBLIC, cls.inputs)
        cls.calls = public(cls.inputs)
        cls.keys = list(map(json.loads, (cls.root / PRIVATE).read_bytes().splitlines()))
        cls.ledger, cls.engine = cls.folder / "fake", Fake()
        with redirect_stdout(io.StringIO()):
            run(cls.inputs, "4b", cls.ledger, cls.engine, {}, 64)
        cls.manifest, cls.rows, _ = replay(cls.inputs, "4b", cls.ledger)

    def test_parent_and_disjoint_rates(self):
        docs = Path(__file__).resolve().parents[1] / "docs/phase4b1-evidence"
        for name, digest in pin()["phase4b1"].items():
            self.assertEqual(sha((docs / name).read_bytes()), digest)
        old = {row.split()[1] for p, _ in source() for row in p["prompt"].splitlines()[-4:-2]}
        old.update(f"0.{n:03d}" for a, b, *_ in previous.TABLES + earlier.TABLES for n in (a, b))
        new = {v for c in self.calls for v in re.findall(r"0\.\d{3}", c["prompt"])}
        self.assertEqual(len(new), 16)
        self.assertFalse(old & new)
        self.assertEqual(pin()["required"], 7)
        seen = {int(v.split(".")[1]) for v in old}
        rng = Random(f"{SEED}/rates")
        for (a, b, order), chosen in zip(previous.TABLES, TABLES, strict=True):
            gap = abs(a - b)
            possible = [(i, i + gap) for i in range(300, 951 - gap)
                        if i not in seen and i + gap not in seen
                        and (i // 10 == (i + gap) // 10) == (a // 10 == b // 10)
                        and (i // 100 == (i + gap) // 100) == (a // 100 == b // 100)
                        and (i % 10 < (i + gap) % 10) == (min(a, b) % 10 < max(a, b) % 10)]
            low, high = rng.choice(possible)
            seen.update((low, high))
            self.assertEqual(chosen, (high, low, order) if a > b else (low, high, order))

    def test_worker_identities(self):
        self.assertEqual(pin()["worker"]["4b"], previous.pin()["worker"]["4b"])
        worker = provenance() | dict(runtime=version_map(), device="Apple M4 Pro", worker_python="3.12.12",
                                     network_denied=True, canary_denied=True, stop_ids=[248044, 248046])
        self.assertEqual(sha(json_bytes(worker)), pin()["worker"]["9b"])
        self.assertEqual(worker["model"], "mlx-community/Qwen3.5-9B-4bit")
        self.assertEqual(worker["runtime"]["mlx-lm"], "0.32.2")
        with self.assertRaisesRegex(ValueError, "snapshot"):
            verify(self.inputs)

    def test_exact_crossing_and_visible_keys(self):
        calls, tables = schedule(self.inputs / PUBLIC)
        self.assertEqual((len(calls), len(tables)), (64, 8))
        old = previous.build()
        old_text = {}
        for p, k in zip(old[PUBLIC].splitlines(), old[PRIVATE].splitlines(), strict=True):
            prev = json.loads(k)
            old_text[prev["mode"], prev["table"], prev["direction"], prev["first"]] = json.loads(p)["prompt"]
        layout, pairs = {}, {}
        for p, k in zip(calls, self.keys, strict=True):
            self.assertEqual(set(p), {"call", "prompt", "prompt_sha256", "cap"})
            self.assertEqual(p["call"], k["call"])
            (mode, numbers, d, first), expected = parse(p)
            self.assertEqual((mode, d, first, expected), tuple(k[f] for f in ("mode","direction","first","expected")))
            self.assertEqual(k["gap"], abs(numbers[0] - numbers[1]) * 1000)
            t = k["table"]
            self.assertEqual(layout.setdefault(t, numbers), numbers)
            index = mode, t, d, first
            text = p["prompt"]
            lines = text.splitlines()
            order = "".join(s[0] for s in lines[-1].split("from ")[1].split(".")[0].split(", "))
            self.assertEqual(order, k["order"])
            self.assertCountEqual(order, "ABI")
            masked = re.sub(r"0\.\d{3}", "?", text)
            self.assertEqual(masked, re.sub(r"0\.\d{3}", "?", old_text[index]))
            if mode == "generic":
                self.assertNotRegex(text, "energy|kg|kWh|eligible|production|intensity")
            pairs[mode, t, d, first] = (lines[1], *lines[4:])
        for t, d, first in product(range(1, 9), ("higher", "lower"), "AB"):
            self.assertEqual(pairs["plain", t, d, first], pairs["generic", t, d, first])

    def test_balance(self):
        for mode, direction, first in product(("plain", "generic"), ("higher", "lower"), "AB"):
            group = [k for k in self.keys if (k["mode"], k["direction"], k["first"]) == (mode, direction, first)]
            self.assertEqual(Counter((k["expected"], k["gap"]) for k in group),
                             dict.fromkeys(product("AB", (7, 315)), 2))
            self.assertEqual(Counter(k["order"].index(k["expected"]) for k in group), {0: 3, 1: 2, 2: 3})
            self.assertEqual(Counter((k["order"], k["expected"]) for k in group),
                             dict.fromkeys(product(("ABI", "BIA", "IBA", "AIB"), "AB"), 1))

    def test_dispatch_and_integrity(self):
        self.assertEqual(self.engine.sent, [(c["prompt"], []) for c in self.calls])
        self.assertFalse((self.inputs / PRIVATE).exists())
        self.assertEqual(self.manifest["source"], MOCK)
        for folder, budget in ((self.ledger, 64), (self.folder / "wrong", 65)):
            with self.assertRaises(ValueError):
                run(self.inputs, "4b", folder, self.engine, {}, budget)
        for change in (dict(seed=7), dict(block="9b"), dict(retries=1), dict(source=LOCAL),
                       dict(inputs=[]), dict(sampling="other")):
            with self.assertRaises(ValueError):
                validate("4b", self.calls, self.manifest | change)
        with self.assertRaises(ValueError):
            check(self.root, "4b", self.manifest, self.rows[::-1])
        drift = self.folder / "drift"
        shutil.copytree(self.root, drift)
        with (drift / PRIVATE).open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            verify_panel(drift)
        with (drift / PUBLIC).open("ab") as stream:
            stream.write(b"\n")
        with self.assertRaises(ValueError):
            public(drift)
        dest = self.folder / "mock-export"
        record(self.root, "4b", self.ledger, dest)
        with self.assertRaises(ValueError):
            audit(self.root, "4b", dest)

    def test_shortcut_controls_and_direction(self):
        d = observations(self.root, self.rows)
        summary = compare(dict.fromkeys(MODELS, d))
        self.assertFalse(summary["both_primary_pass"])
        self.assertEqual(len(summary["controls"]), 10)
        for name, ctrl in summary["controls"].items():
            expected = 4 if name.startswith("higher_") else 0
            self.assertEqual(ctrl, dict(correct=16, complete=expected))
        rows = deepcopy(self.rows)
        for row, k in zip(rows, self.keys, strict=True):
            row["raw"]["response"]["text"] = d[k["mode"], k["table"], "higher", k["first"]]["expected"]
        stats = score(self.root, rows)["modes"]["plain"]
        self.assertEqual(stats["numeric_pairs"]["higher"], {"both_correct": 8})
        self.assertEqual(stats["numeric_pairs"]["lower"], {"both_wrong": 8})
        self.assertEqual(stats["directions"], {"always_larger": 16})
        self.assertEqual(stats["complete_tables"], [])

    def test_boundary_missing_invalid_and_defer(self):
        rows = deepcopy(self.rows)
        for row, k in zip(rows, self.keys, strict=True):
            row["raw"]["response"]["text"] = "\t" + k["expected"] + "\n"
        perfect = observations(self.root, rows)
        idx = [next(j for j, k in enumerate(self.keys) if k["table"] == i and k["mode"] == "plain")
               for i in range(1, 5)]
        rows[idx[0]]["raw"]["response"]["text"] = "INSUFFICIENT"
        seven = observations(self.root, rows)
        rows[idx[1]]["raw"]["response"]["text"] = "A."
        six = observations(self.root, rows)
        self.assertTrue(compare({"4b": seven, "9b": perfect})["both_primary_pass"])
        test = compare({"4b": six, "9b": seven})
        self.assertEqual(test["primary_screen"], {"4b": False, "9b": True})
        self.assertFalse(test["both_primary_pass"])
        self.assertFalse(test["phase4c1_authorized"])
        self.assertEqual(test["generic_minus_plain_calls"], {"4b": 2, "9b": 1})
        self.assertEqual(test["difference_9b_minus_4b_calls"], -1)
        self.assertEqual(len(test["complete_tables"]["4b"]["generic"]), 8)
        rows[idx[2]].update(state="missing", raw=None)
        rows[idx[3]].update(state="interrupted", raw=None)
        stats = score(self.root, rows)["modes"]["plain"]
        self.assertEqual(stats["outcomes"], dict(correct_choice=28, invalid=1, unnecessary_abstention=1,
                                                 missing=1, failed=1))
        self.assertEqual(stats["complete_tables"], [5, 6, 7, 8])
        broken = deepcopy(perfect)
        idx = next(k for k in broken if k[0] == "generic")
        broken[idx].update(state="missing", correct=False, action=None, valid=False)
        self.assertFalse(compare({"4b": perfect, "9b": broken})["both_primary_pass"])

    def test_no_retry_after_transport_failure(self):
        engine, ledger = Fake(), self.folder / "failed"
        engine.failure = TimeoutError
        with self.assertRaises(TimeoutError):
            run(self.inputs, "9b", ledger, engine, {}, 64)
        self.assertEqual(engine.sent, [(c["prompt"], [32]) for c in self.calls[:2]])
        result = record(self.root, "9b", ledger)
        self.assertEqual(result["usage"]["states"], dict(completed=1, failed=1, missing=62))
        self.assertEqual(result["modes"]["plain"]["scheduled"], 32)
