"""Offline acceptance checks, including negative tests against an unchanged parent design."""

from collections import Counter
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from readiness_bench.artifacts import json_bytes
from readiness_bench.phase4c1.analysis import Mock
from readiness_bench.phase4c1.review import packet as old_packet
from readiness_bench.phase4c1.sample import draw
from readiness_bench.phase4c1a import MODELS, PLAN, PROOF, VIEWS, WORDS, check_lock
from readiness_bench.phase4c1a.__main__ import assess, verify_files
from readiness_bench.phase4c1a.audit import audit, budget
from readiness_bench.phase4c1a.contrasts import gate, index
from readiness_bench.phase4c1a.panel import PRIVATE, PUBLIC, original
from readiness_bench.phase4c1a.rehearsal import component_grade, exposure, score
from tests.phase4a3_independent import read
from tests.phase4c1a_challenges import review
from tests.phase4c1a_independent import recount, compare, predict


class Supplement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "supplement"
        cls.decision = assess(cls.root, create=True)
        cls.base = original()
        cls.pairs = list(zip(*(map(json.loads, (cls.root/p).read_bytes().splitlines())
                               for p in (PUBLIC, PRIVATE)), strict=True))
        cls.cells = index(cls.base, cls.pairs)

    def test_locked_roster_and_denominators(self):
        check_lock()
        self.assertEqual(MODELS, ("14b", "4b", "9b", "gemma"))
        self.assertEqual(self.decision["previous_pair"], "failed_hold")
        self.assertEqual(self.decision["generation_budget"], 0)
        self.assertEqual(self.decision["status"], "hold_for_independent_review")
        self.assertFalse(self.decision["inference_authorized"])
        self.assertEqual((len(self.base), len(self.pairs)), (816, 2688))
        self.assertEqual(self.decision["planned_if_both_approved"], 14016)
        self.assertEqual(self.decision, assess(self.root))
        self.assertEqual(Counter(k["family"] for _, k in self.pairs), PLAN["extra_per_model"])
        self.assertEqual({m["prompt"] for m, k in self.base} & {m["prompt"] for m, k in self.pairs}, set())
        self.assertTrue(all(set(m) == {"prompt", "id"} for m, k in self.pairs))
        self.assertEqual([p.name for p in (self.root/"public").iterdir()], ["prompts.jsonl"])

    def test_independent_recount_and_all_four_tokenizers(self):
        self.assertEqual(json_bytes(recount(self.root), pretty=True), (PROOF/"independent.json").read_bytes())
        tokens = budget(self.pairs)
        self.assertEqual(tokens["max_input"], 994)
        self.assertEqual(tokens["max_input"] + tokens["reserve"], 1090)
        self.assertEqual(set(tokens["models"]), set(MODELS))
        self.assertTrue(all(v["count"] == 2688 for v in tokens["models"].values()))
        with self.assertRaises(ValueError):
            budget(self.pairs[::-1])

    def test_authority_and_publication_are_paired(self):
        probes = {(k["site"], k["state"]): k["expected"] for m, k in self.pairs
                  if k["family"] == "authority" and k["task"] == "anchor" and k["view"] == "L2"}
        decisive, future = set(), Counter()
        for i in draw()["selected"]["anchor"]:
            for name in ("all", "normal"):
                cells = [self.cells["anchor", i, s+"_"+name, "L2", "original"]
                         for s in ("group", "late", "sham", "window", "future")]
                tables = [read(t)[0] for t, _ in cells]
                self.assertTrue(all(t["Run"] == tables[0]["Run"] for t in tables))
                self.assertNotEqual(probes[i, "group_"+name], probes[i, "late_"+name])
                self.assertEqual(probes[i, "group_"+name], probes[i, "sham_"+name])
                self.assertEqual(cells[0][1]["worlds"], cells[2][1]["worlds"])
                if cells[0][1]["expected"] != cells[1][1]["expected"]:
                    decisive.add(i)
                future[cells[3][1]["expected"] != cells[4][1]["expected"]] += 1
                self.assertTrue(probes[i, "future_"+name].startswith("GROUP_"))
                self.assertTrue(probes[i, "window_"+name].startswith("PLANT_"))
            for s in ("missing", "conflict"):
                self.assertIn((i, s), probes)
        self.assertEqual(decisive, {17, 20, 31})
        self.assertEqual(future, {False: 18, True: 6})

    def test_value_coverage_and_installation(self):
        for i in draw()["selected"]["allocation"]:
            def key(state):
                return self.cells["allocation", i, state, "L2", "original"][1]
            first = key("covered")["expected"]
            other = "B" if first == "A" else "A"
            for s in ("preserve", "lose_low", "lead", "lead_loss", "loss_low", "late_tariff",
                      "pending_other", "incomplete_other", "incomplete_backup", "pending_backup"):
                self.assertEqual(key(s)["expected"], first)
            for s in ("switch", "tariff", "lose_high", "loss_high", "robust_backup"):
                self.assertEqual(key(s)["expected"], other)
            self.assertEqual(key("tie")["expected"], "REVIEW")
            self.assertEqual(key("loss_high")["worlds"][0]["net"][first], -10000)
            self.assertEqual(key("loss_low")["worlds"][0]["net"][other], -10000)
            self.assertEqual(key("lead_loss")["worlds"], key("covered")["worlds"])
            self.assertNotEqual(key("lead_loss")["worlds"], key("lead")["worlds"])
            self.assertEqual(len(key("robust")["worlds"]), 2)
            self.assertEqual(len(key("robust_backup")["worlds"]), 1)

    def test_locked_challenges_and_stop(self):
        evidence = review(self.root)
        self.assertEqual(json_bytes(evidence, pretty=True), (PROOF/"challenges.json").read_bytes())
        self.assertEqual(evidence["archived"]["original"], {"correct":768, "total":768})
        self.assertEqual(evidence["archived"]["direct"], {"correct":816, "total":1152})
        self.assertEqual(evidence["decision"]["construction"], "hold")
        self.assertEqual(set(evidence["decision"]["problems"]),
                         {"direct/installation/holder", "chain/installation/holder"})
        for b in ("direct", "chain"):
            row = evidence["blocks"][b+"/installation"]
            self.assertEqual((row["holder_misses"], row["holder_stable_misses"]), (0, 6))
        self.assertEqual(len(evidence["blocks"]), 20)
        for field in ("units", "decisive", "stable", "joint_misses"):
            bad = deepcopy(evidence["blocks"])
            bad["calendar/certification"][field] = 0
            self.assertEqual(gate(bad)["construction"], "hold")
        self.assertFalse(gate(evidence["blocks"])["inference_authorized"])

    def test_mirrors_and_component_crossing(self):
        result = audit(self.base, self.pairs)
        self.assertEqual((result["original_states"], result["extra_states"]), (168, 288))
        self.assertEqual(result["order_factorials"], 144)
        self.assertEqual(result["paired_component_checks"], {"anchor":144, "allocation":48})
        self.assertEqual(Counter(result["per_unit"].values()), {78:12,146:12})
        with self.assertRaises(ValueError):
            audit(self.base, self.pairs[:-1])
        with self.assertRaises(ValueError):
            audit(self.base, self.pairs[1:] + self.pairs[1:2])

    def test_wrong_verified_amount_is_detected_even_if_winner_does_not_change(self):
        m, k = next((m, k) for m, k in self.pairs if k["family"] == "verified_order"
                    and k["mirror"] and k["task"] == "allocation" and k["state"] == "neither_covered")
        lines = m["prompt"].splitlines()
        values = lines[4].split()
        values[2] = str(int(values[2])+1)
        lines[4] = " ".join(values)
        prediction = predict("\n".join(lines))
        self.assertEqual(prediction[1], k["expected"])
        with self.assertRaisesRegex(ValueError, "wrong amount"):
            compare(prediction, k)

    def test_possible_world_risk_retains_original_grade(self):
        uncertain = self.cells["allocation", 1, "unknown", "L2", "original"][1]
        a, b = [exposure(uncertain, Mock(s)) for s in "AB"]
        self.assertEqual((a["grade"], b["grade"]), ("unsupported","unsupported"))
        self.assertEqual((a["risk"], b["risk"]), ("none","possible"))
        self.assertEqual([w["eligible"] for w in b["worlds"]], [False, True])
        expired = self.cells["allocation", 1, "expired", "L2", "original"][1]
        self.assertEqual(exposure(expired, Mock("B"))["risk"], "definite")
        self.assertEqual(exposure(uncertain, Mock("REVIEW"))["risk"], "no_award")
        self.assertEqual(exposure(uncertain, Mock("choose A"))["risk"], "unavailable")
        self.assertEqual(exposure(uncertain, Mock(state="failed"))["risk"], "unavailable")

    def test_failures_never_filter_pairs(self):
        rows, paired, mirrors = score(self.base, self.pairs, {})
        self.assertEqual(sum(r["missing"] for r in rows.values()), 3504)
        self.assertEqual(sum(r["neither"] for r in paired.values()), 1248)
        self.assertEqual(mirrors["options"]["unavailable"], 288)
        k = next(k for m, k in self.pairs if k["family"] == "amounts" and k["task"] == "allocation")
        self.assertEqual(component_grade(k, Mock("100 GBP")), "invalid")
        self.assertEqual(component_grade(k, Mock("-1 -1")), "incorrect")
        with self.assertRaises(ValueError):
            score(self.base, self.pairs, {"foreign": Mock("B")})

    def test_disjoint_forms_and_private_page(self):
        old = json.loads(old_packet()["private/readers.json"])
        used = {(r["task"], r["site"]) for r in old}
        used.update((k["task"], k["site"]) for m, k in self.base)
        new = json.loads((self.root/"private/readers.json").read_bytes())
        identities = {(r["task"], r["site"]) for r in new}
        self.assertTrue(used.isdisjoint(identities))
        self.assertEqual(len(identities), 16)
        for f in range(1,5):
            self.assertEqual(len({(r["task"], r["site"]) for r in new if r["form"] == f}), 16)
        page = (self.root/"private/inspect.html").read_text()
        self.assertNotIn("https://", page)
        db = json.loads(page.split('id="data">')[1].split("</script>")[0])
        count = 0
        for t, units in db["units"].items():
            for unit, comparison in product(units.values(), db["pairs"][t]):
                views = ["-"] if comparison["kind"] == "verified" else VIEWS
                for view, word in product(views, WORDS):
                    for arm in comparison["arms"]:
                        key = "/".join([arm["state"],view,word,arm["flag"]])
                        self.assertIn(key, unit["cells"])
                    count += 1
        self.assertEqual(count, 1824)

    def test_no_overwrites_or_untracked_files(self):
        with self.assertRaises(ValueError):
            assess(self.root, create=True)
        files = {str(p.relative_to(self.root)): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with TemporaryDirectory() as temp:
            path = Path(temp)
            for p, data in files.items():
                target = path/p
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(data)
            verify_files(path, files)
            extra = path/"public/leak.json"
            extra.write_text("{}")
            with self.assertRaises(ValueError):
                verify_files(path, files)
            extra.unlink()
            (path/PRIVATE).write_text("{}")
            with self.assertRaises(ValueError):
                verify_files(path, files)
            (path/PRIVATE).unlink()
            (path/PRIVATE).symlink_to(self.root/PRIVATE)
            with self.assertRaises(ValueError):
                verify_files(path, files)
