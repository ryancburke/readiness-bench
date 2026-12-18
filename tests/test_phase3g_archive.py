"""Offline checks on the actual Phase 3G recording, independent of the model runtime."""

import json
import unittest
from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.phase3d.panel import build as original
from readiness_bench.phase3g.archive import audit, repeat_check
from readiness_bench.phase3g.panel import PRIVATE, PUBLIC, public, verify_panel

DOCS = Path(__file__).resolve().parents[1] / "docs"
FOLDER = DOCS / "phase3g-evidence" / "14b"
DIGEST = "37c7d76d0b5ac6fa223e4ee3f32824d1d4f6a1f1eedb96d8b46ab30e07712292"
POLICIES = ("ALL", "NORMAL")


def actual_rates():
    """Rejoin the earlier raw meter readings without the generator's SQL or scoring key."""
    files = original()
    rates = {}
    for msg, key in zip(map(json.loads, files[PUBLIC].splitlines()),
                        map(json.loads, files[PRIVATE].splitlines()), strict=True):
        if (key["compute"], key["schema"], key["rule"]) != ("raw", "named", "UNKNOWN"):
            continue
        lines = msg["prompt"].splitlines()
        assignments = [row.split() for row in lines[8:12]]
        runs = defaultdict(list)
        for row in lines[14:20]:
            _, meter, day, category, kg, kwh = row.split()
            [line] = [l for l, m, start, end in assignments if meter == m and int(start) <= int(day) < int(end)]
            runs[line].append((category, int(kg), int(kwh)))
        for line, policy in product("AB", POLICIES):
            inc = [(kg, kwh) for typ, kg, kwh in runs[line] if typ == "normal" or policy == "ALL"]
            rates[key["site"], key["variant"], policy, line] = Fraction(sum(y for _, y in inc), sum(x for x, _ in inc))
    return rates


class RecordedDirectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "panel"
        verify_panel(cls.root, create=True)
        cls.calls = public(cls.root)
        cls.keys = list(map(json.loads, (cls.root / PRIVATE).read_bytes().splitlines()))
        cls.report, cls.rows = audit(cls.root, FOLDER)

    def test_archive_and_original_repeats(self):
        self.assertEqual(digest(FOLDER), DIGEST)
        repeats = repeat_check(self.root, FOLDER, DOCS / "phase3f-evidence" / "14b")
        self.assertEqual(repeats, json.loads((FOLDER.parent / "repeats.json").read_bytes()))
        self.assertEqual(repeats["counts"]["scheduled"], 144)
        self.assertEqual(len(repeats["differences"]), 0)
        self.assertEqual(self.report["usage"]["states"], {"completed": 576})
        self.assertEqual({r["raw"]["input_tokens"] for r in self.rows}, {124})
        self.assertEqual({r["raw"]["response"]["finish"] for r in self.rows}, {"stop"})

    def test_original_meter_records_and_displayed_values(self):
        rates, counts, matched = actual_rates(), Counter(), Counter()
        subset = {k["site"] for k in self.keys if k["variant"] != "base"}
        self.assertEqual(len(subset), 8)
        self.assertEqual(len(rates), 288)
        for msg, k, row in zip(self.calls, self.keys, self.rows, strict=True):
            i, v = k["site"], k["variant"]
            text = msg["prompt"].splitlines()
            displayed = {l: Fraction(n) for l, n in (line.split() for line in text[5:7])}
            [origin] = [o for o in POLICIES if all(
                abs(rates[i, v, o, l] - displayed[l]) <= Fraction(1, 2000) for l in "AB")]
            cue = text[-2].split()[-1].strip(".")
            direction = text[0].split()[5]
            self.assertEqual((origin, cue, direction), (k["origin"], k["cue"], k["direction"]))
            ordered = sorted("AB", key=lambda l: rates[i, v, origin, l])
            self.assertEqual(ordered, sorted("AB", key=displayed.get))
            target = ordered[int(direction == "higher")]
            self.assertEqual(target, k["expected"])
            answer = row["raw"]["response"]["text"].strip(" \r\n\t")
            cell = f"{origin}.{cue}.{direction}"
            if v == "base":
                counts[cell] += int(answer == target)
            if i in subset:
                matched[cell, v] += int(answer == target)
        for name, result in self.report["base"].items():
            self.assertEqual(counts[name], result["correct"])
        for name, group in self.report["matched_eight"].items():
            for v, result in group.items():
                self.assertEqual(matched[name, v], result["correct"])

    def test_direction_and_cue_decomposition(self):
        bands = self.report["effects_pp"]
        self.assertEqual(len(bands), 19)
        for d in ("higher", "lower", "joint"):
            self.assertAlmostEqual(bands[d+".cue"]["estimate"] + bands[d+".origin"]["estimate"],
                                   bands[d+".diagonal"]["estimate"], places=5)
        for name, counts in self.report["cue_pairs"].items():
            o, d = name.split(".")
            self.assertEqual(counts["completed"], 48)
            self.assertEqual(counts["completed_pp"], bands[f"{d}.cue_on_{o}"]["estimate"])
        for name, patterns in self.report["direction_pairs"].items():
            self.assertEqual(sum(patterns.values()), 48)
            for d, key in (("higher", "always_larger"), ("lower", "always_smaller")):
                self.assertEqual(patterns.get("both_correct", 0) + patterns.get(key, 0),
                                 self.report["base"][name+"."+d]["correct"])

    def test_paired_row_order_and_invariant_small_choices(self):
        observations = {}
        for msg, k, row in zip(self.calls, self.keys, self.rows, strict=True):
            answer = row["raw"]["response"]["text"].strip(" \r\n\t")
            self.assertIn(answer, ("A", "B"))
            index = tuple(k[f] for f in ("site", "origin", "cue", "direction", "variant"))
            observations[index] = (answer, msg["prompt"].splitlines()[5][0])
        for cue, high, paired, first, swapped in (("ALL", 44, 28, 84, 14), ("NORMAL", 3, 3, 51, 2)):
            base = [idx for idx in observations if idx[2:] == (cue, "higher", "base")]
            self.assertEqual(len(base), 96)
            self.assertEqual(sum(observations[idx][0] == observations[idx][1] for idx in base), first)
            self.assertEqual(sum(self.report["base"][f"{o}.{cue}.higher"]["correct"] for o in POLICIES), high)
            self.assertEqual(sum(self.report["direction_pairs"][f"{o}.{cue}"]["both_correct"]
                                 for o in POLICIES), paired)
            alternates = [idx for idx in observations if idx[2:] == (cue, "higher", "evidence")]
            self.assertEqual(len(alternates), 16)
            self.assertEqual(sum(observations[idx][0] != observations[(*idx[:-1], "base")][0]
                                 for idx in alternates), swapped)
