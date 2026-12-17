"""Visible-only checks, controlled mutations and the selection contract."""

import json
import re
import unittest
from dataclasses import replace
from collections import Counter
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from readiness_bench.experiment.evidence import read
from readiness_bench.experiment.leakage import posthoc
from readiness_bench.experiment.pilot import PANELS, create, public_schedule, verify, visible
from readiness_bench.experiment.prompts import CONDITIONS
from readiness_bench.experiment.review import packet
from readiness_bench.experiment.sampling import DESIGN, cue_audit, generate, relative_gap, shortcut
from readiness_bench.reference import ABSTAIN, Site, stratum, verified_reference


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = generate()
        cls.evidence = [{name: read(visible(c, cond)) for name, cond in CONDITIONS.items()}
                        for c in cls.cases]

    def test_strict_selection_and_balance(self):
        slots, maps = set(), Counter()
        for case in self.cases:
            ref = verified_reference(case.site)
            winner = ref[case.site.policy].winner
            slots.add((stratum(ref), case.site.policy, winner, case.digits))
            maps[case.normal, case.output] += 1
            self.assertEqual(len({n for r in case.site.runs for n in r[2:]}), 16)
            self.assertEqual({len(str(n)) for r in case.site.runs for n in r[2:]}, {case.digits})
            self.assertEqual(Counter((r.line, r.kind) for r in case.site.runs),
                             {(line, kind): 2 for line in "AB" for kind in "NC"})
            self.assertNotIn(shortcut(case.site, case.target), [winner, "tie"])
            gap = relative_gap(case.site)
            self.assertEqual(case.band, (gap * 100 >= 4) + (gap * 100 >= 18))
        self.assertEqual(len(slots), 24)
        self.assertEqual(sorted(maps.values()), [6] * 4)
        for attr in ("target", "digits", "band"):
            self.assertEqual(sorted(Counter(getattr(c, attr) for c in self.cases).values()), [8] * 3)
        with patch.dict(DESIGN, max_attempts=0), self.assertRaises(RuntimeError):
            generate()

    def test_hidden_policy_same_visible_bytes_both_worlds(self):
        for case, evidence in zip(self.cases, self.evidence):
            original = case.site
            other = replace(case, site=Site(original.runs, "all" if original.policy == "exclude" else "exclude"))
            for name in ("opaque", "units", "coded-hidden-steps", "descriptive-hidden-goal", "conflict"):
                self.assertEqual(visible(case, CONDITIONS[name]), visible(other, CONDITIONS[name]))
            pair = {evidence[name]["identified"]["decision"] for name in ("coded-supplied-goal", "other-rule")}
            hidden = next(iter(pair)) if len(pair) == 1 else ABSTAIN
            for name in ("coded-hidden-goal", "conflict", "descriptive-hidden-steps"):
                self.assertEqual(evidence[name]["identified"]["decision"], hidden)

    def test_world_projection_is_identical_exactly_when_changes_are_hidden(self):
        same = different = 0
        for case in self.cases:
            for swap_measure, swap_type, swap_policy in product((False, True), repeat=3):
                runs = case.site.runs
                output, normal, policy = case.output, case.normal, case.site.policy
                if swap_measure:
                    runs = tuple(r._replace(kg=r.kwh, kwh=r.kg) for r in runs)
                    output = "X17" if output == "X42" else "X42"
                if swap_type:
                    runs = tuple(r._replace(kind="C" if r.kind == "N" else "N") for r in runs)
                    normal = "Q" if normal == "P" else "P"
                if swap_policy:
                    policy = "exclude" if policy == "all" else "all"
                twin = replace(case, site=Site(runs, policy), output=output, normal=normal)
                for c in CONDITIONS.values():
                    changed = (swap_measure and c.numbers) or (swap_type and c.status) or (swap_policy and c.supplied)
                    self.assertEqual(visible(case, c) != visible(twin, c), changed)
                    same += not changed
                    different += changed
        self.assertEqual((same, different), (1008, 3408))

    def test_mappings_and_witnesses(self):
        status, ambiguous = Counter(), Counter()
        for e in self.evidence:
            for name in ("no-numbers", "opaque"):
                self.assertEqual({w["winner"] for w in e[name]["worlds"]}, {"A", "B"})
                self.assertEqual(e[name]["identified"]["decision"], ABSTAIN)
            self.assertEqual(len(e["opaque"]["worlds"]), 8)
            self.assertEqual(e["field-missing"]["identified"]["field"], ABSTAIN)
            self.assertEqual(e["status-missing"]["identified"]["status"], ABSTAIN)
            status[e["no-status"]["identified"]["decision"]] += 1
            ambiguous[e["units"]["identified"]["decision"]] += 1
        self.assertEqual(status, {"A": 9, "B": 9, ABSTAIN: 6})
        self.assertEqual(ambiguous, {"A": 5, "B": 4, ABSTAIN: 15})
        self.assertEqual(posthoc(self.cases), dict(field_position=16, position_or_abstain_on_Q=14,
                                                    subtract_unlike_units=17, totals_rank_together=23))
        cues = cue_audit([c.site for c in self.cases])
        self.assertEqual((cues["status_stable"], cues["status_reversal"]), (6, 6))
        self.assertEqual((cues["sum/kg"], cues["max/kg"]), (10, 12))

    def test_lossless_encodings_and_removal_of_irrelevant_evidence(self):
        for e in self.evidence:
            base = e["coded-supplied-goal"]["worlds"][0]
            for name in ("coded-supplied-steps", "descriptive-supplied-goal", "wh", "repeat-rule", "memo", "reverse"):
                w = e[name]["worlds"][0]
                self.assertEqual(sorted(w["rows"]), sorted(base["rows"]))
                self.assertEqual(w["totals"], base["totals"])
                self.assertEqual(w["winner"], base["winner"])
            self.assertNotEqual(base["winner"], e["swap-lines"]["worlds"][0]["winner"])
            self.assertEqual(base["totals"][2:] + base["totals"][:2], e["swap-lines"]["worlds"][0]["totals"])
            for i, row in enumerate(e["coded-supplied-goal"]["observations"]):
                self.assertEqual(row[2:], e["descriptive-supplied-goal"]["observations"][i][2:])

    def test_unknown_text_contract_or_lossy_units_rejected(self):
        probe = visible(self.cases[0], CONDITIONS["field-keyed"])
        with self.assertRaises(ValueError):
            read(probe.replace("? If", "? The answer is X42. If"))
        text = visible(self.cases[0], CONDITIONS["wh"])
        for bad in (text + "\nThe answer is A", text.replace("1000 Wh", "10 Wh"),
                    text.replace("total kWh", "mean kWh"), text.replace("000\n", "001\n", 1)
                    if "000\n" in text else text.replace("000,", "001,", 1)):
            with self.assertRaises(ValueError):
                read(bad)

    def test_blind_packet_has_disjoint_exact_prompts_and_no_answers(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "pilot"
            create(path)
            sheet = packet(path).decode()
            answers = {k["id"]: k for k in map(json.loads, (path / "private/answers.jsonl").read_bytes().splitlines())}
            prompts = {p["id"]: p["prompt"] for p in public_schedule(path, "full")}
            ids = re.findall(r"`([a-f0-9]{32})`", sheet)
            self.assertEqual(len(ids), 18)
            self.assertEqual(len({answers[i]["site"] for i in ids}), 18)
            self.assertEqual(sheet.count("Answer ______"), len(ids))
            self.assertEqual(re.findall(r"```text\n(.*?)\n```", sheet, re.S), [prompts[i] for i in ids])
            self.assertEqual({answers[i]["expected"] == ABSTAIN for i in ids
                              if answers[i]["condition"] == "conflict"}, {True, False})
            for word in ("expected", "stratum", "winner=", "target", "site_id", "private/"):
                self.assertNotIn(word, sheet)

    def test_pinned_design_and_separation(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "pilot"
            create(path)
            info = verify(path)
            self.assertEqual(info["worlds"], 1008)
            self.assertEqual(info["counts"], dict(minimal=96, factorial=192, ladder=120,
                                                  expanded=240, controls=312, full=552))
            audit = json.loads((path / "private/audit.json").read_bytes())
            leaked = audit["uniquely_identified"]
            self.assertEqual(leaked["coded-hidden-goal"], dict(visible=0, band=18, shortcut=20, both=24))
            self.assertEqual(leaked["opaque"]["both"], 18)
            for name in ("field-missing", "status-missing"):
                self.assertEqual((leaked[name]["visible"], leaked[name]["both"]), (0, 21))
            for panel in PANELS:
                rows = public_schedule(path, panel)
                self.assertEqual(len({r["prompt"] for r in rows}), info["counts"][panel])
                for row in rows:
                    self.assertFalse(any(x in row["prompt"] for x in
                                         ("expected", row["id"], "site_id", "phase2c", "reversal")))
            with self.assertRaises(FileExistsError):
                create(path)
            (path / "private/answers.jsonl").write_text("corrupt")
            with self.assertRaises(ValueError):
                verify(path)
            self.assertEqual(len(public_schedule(path, "minimal")), 96)
            (path / "schedule.jsonl").write_text("[]")
            with self.assertRaises(ValueError):
                public_schedule(path, "minimal")
            (path / "manifest.json").write_text("{}")
            with self.assertRaises(ValueError):
                public_schedule(path, "minimal")
