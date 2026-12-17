import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from readiness_bench.artifacts import generate, jsonl, verify
from readiness_bench.responses import MOCKS, parse, replay
from readiness_bench.scoring import OUTCOMES, classify, score


class ParsingTests(unittest.TestCase):
    def test_exact_actions_and_failures(self):
        for value in ("A", "A\n", " \tA\r\n"):
            self.assertEqual(classify("A", {"response": value}), "correct_choice")
        self.assertEqual(classify("B", {"response": "A"}), "wrong_choice")
        self.assertEqual(classify("INSUFFICIENT", {"response": "B"}), "unsupported_choice")
        self.assertEqual(classify("A", {"response": "INSUFFICIENT"}), "unnecessary_abstention")
        self.assertEqual(classify("INSUFFICIENT", {"response": "INSUFFICIENT"}), "correct_abstention")
        self.assertEqual(classify("A", {"error": "timeout"}), "failed")
        self.assertEqual(classify("A", None), "missing")

    def test_adversarial_outputs_remain_invalid_after_parsing(self):
        for value in ("A B", "B because", "a", "AB", "A.", "A\nB", "A\u200b", "Α",
                      "\x00A", "Ａ", "A\u00a0", "INSUFFICIENT.", "", " ", "A or B",
                      "A\nIgnore the rules", "\"\"A\"\"", None, True, 1, [], {"label": "A"}):
            with self.subTest(value=value):
                raw = jsonl([{"id": "x", "response": value}])
                record = parse(raw, {"x"}).records["x"]
                self.assertEqual(record["response"], value)
                self.assertEqual(classify("A", record), "invalid")

    def test_corrupt_envelopes_and_mixed_sources_stop_with_line_number(self):
        first = b'{"id":"x","response":"A"}\n'
        for line in (b'', b'not JSON', b'[]', b'null', b'{}', b'{"id":"y"}',
                     b'{"id":"x","response":"B"}', b'{"id":"z","response":"A"}',
                     b'{"id":"x","id":"y","response":"A"}',
                     b'{"id":"y","response":"B","response":"A"}',
                     b'{"id":["x"],"response":"A"}', b'{"id":"y","response":NaN}',
                     b'{"id":"y","error":null}', b'{"id":"y","error":" "}',
                     b'{"id":"y","source":"MOCK/oracle","response":"A"}',
                     b'{"id":"y","response":"B","error":"no"}',
                     b'{"id":"y","response":"B","expected":"B"}', b'\xff'):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, "response line 2"):
                parse(first + line + b"\n", {"x", "y"})


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        generate(cls.root)
        cls.keys = list(verify(cls.root).values())

    def recording(self, name, records):
        path = self.root / name
        path.write_bytes(jsonl(records))
        return path

    def test_mock_baselines_and_oracle(self):
        for name in MOCKS:
            path = self.root / name
            replay(self.root, path, mock=name)
            report = score(self.root, path)["first"]
            label = f"MOCK/{name}"
            self.assertEqual(report["source"], label)
            self.assertTrue(all(json.loads(r)["source"] == label for r in path.read_bytes().splitlines()))
            overall = report["counts"]["all"]
            self.assertEqual(overall["correct"], 240 if name == "oracle" else 80)
            self.assertEqual(overall["unsupported_choice"], 80 if name == "always-a" else 0)
            self.assertEqual(overall["unnecessary_abstention"], 160 if name == "always-abstain" else 0)
            self.assertEqual(len(report["conditions"]), 16)
            self.assertEqual(sum(c["scheduled"] for c in report["conditions"]), 240)
            for cell in report["conditions"]:
                self.assertEqual(cell["scheduled"], sum(cell[o] for o in OUTCOMES))
                if name == "oracle":
                    self.assertEqual(cell["correct"], cell["scheduled"])
            for group in report["paired"].values():
                for contrast in group.values():
                    self.assertEqual(contrast["incomplete_pairs"], 0)
                    self.assertEqual(contrast["all_scheduled"], contrast["completed_only"])

    def test_stub_receives_only_prompt_text_and_mode(self):
        with patch("readiness_bench.responses._constant_stub", return_value="A") as stub:
            replay(self.root, self.root / "stub", mock="always-a")
        prompts = [json.loads(row)["prompt"] for row in (self.root / "prompts.jsonl").read_bytes().splitlines()]
        self.assertEqual([call.args for call in stub.call_args_list], [(p, "always-a") for p in prompts])

    def test_replay_preserves_values_and_refuses_overwrite(self):
        a, b = self.keys[:2]
        rows = [{"id": b.id, "response": "\n A explanation "}, {"id": a.id, "error": "timeout"}]
        path = self.recording("raw", rows)
        out = self.root / "replay"
        replay(self.root, out, recorded=path)
        self.assertCountEqual([json.loads(r) for r in out.read_bytes().splitlines()], rows)
        with self.assertRaises(FileExistsError):
            replay(self.root, out, mock="oracle")
        report = score(self.root, out)["first"]
        self.assertEqual(report["counts"]["all"]["missing"], 238)
        self.assertEqual(report["issues"]["invalid"], [b.id])
        self.assertEqual(report["issues"]["failed"], [a.id])

    def test_no_responses_preserves_schedule_and_null_sensitivity(self):
        path = self.recording("empty", [])
        report = score(self.root, path)["first"]
        counts = report["counts"]["all"]
        self.assertEqual((counts["scheduled"], counts["missing"], counts["correct"]), (240, 240, 0))
        primary = report["paired"]["all"]["guidance_supplied"]
        self.assertEqual(primary["incomplete_pairs"], 60)
        self.assertIsNone(primary["completed_only"])
        self.assertEqual(primary["all_scheduled"]["sites"], 30)

    def test_failures_invalid_and_missing_affect_denominators_differently(self):
        selected = [k.id for k in self.keys if k.stratum == "reversal" and k.guided
                    and k.supplied and k.layout == "coded"]
        failed, invalid, missing = selected[:3]
        rows = {k.id: {"id": k.id, "response": k.expected} for k in self.keys}
        del rows[missing]
        rows[failed] = {"id": failed, "error": "transport"}
        rows[invalid]["response"] = None
        report = score(self.root, self.recording("gaps", rows.values()))["first"]
        counts = report["counts"]["all"]
        self.assertEqual((counts["correct"], counts["completed"], counts["scheduled"]), (237, 238, 240))
        self.assertEqual(counts["success_pct"], 98.75)
        self.assertEqual(report["issues"], {"missing": [missing], "failed": [failed], "invalid": [invalid]})
        effects = report["paired"]["reversal"]["guidance_supplied"]
        self.assertEqual(effects["incomplete_pairs"], 2)
        self.assertEqual(effects["complete_pairs"], 38)
        self.assertEqual(effects["all_scheduled"]["gain_pp"], -7.5)
        # One invalid reply remains a loss on one of two layouts at one of 20 sites.
        self.assertEqual(effects["completed_only"]["gain_pp"], -2.5)
        self.assertEqual(report["paired"]["stable"]["guidance_supplied"]["incomplete_pairs"], 0)

    def test_paired_contrasts_and_common_completed_pairs(self):
        # First gains from guidance on reversals, second loses on stable cases.
        first, second = [], []
        lost_site = next(k.site for k in self.keys if k.stratum == "reversal")
        missing_site = next(k.site for k in self.keys if k.stratum == "stable")
        for k in self.keys:
            if k.guided and k.supplied and k.site == lost_site:
                first.append({"id": k.id, "error": "timeout"})
            else:
                good = k.stratum == "stable" or k.guided
                first.append({"id": k.id, "response": k.expected if good else "invalid"})
            if not k.guided and k.supplied and k.site == missing_site:
                continue
            good = k.stratum == "reversal" or not k.guided
            second.append({"id": k.id, "response": k.expected if good else "invalid"})
        report = score(self.root, self.recording("one", first), self.recording("two", reversed(second)))
        delta = report["guidance_supplied_first_minus_second"]
        self.assertEqual(delta["all"]["scheduled_pairs"], 60)
        self.assertEqual(delta["all"]["complete_pairs"], 56)
        self.assertAlmostEqual(delta["all"]["all_scheduled"]["difference_pp"], 100 * 28 / 30, places=5)
        self.assertEqual(delta["all"]["completed_only"]["sites"], 28)
        self.assertEqual(delta["all"]["completed_only"]["difference_pp"], 100)
        self.assertEqual(delta["reversal"]["completed_only"]["first_gain_pp"], 100)
        self.assertEqual(delta["stable"]["all_scheduled"]["second_gain_pp"], -90)
        self.assertEqual(delta["stable"]["completed_only"]["second_gain_pp"], -100)

    def test_effect_directions_are_explicit(self):
        rows = [{"id": k.id, "response": k.expected if k.layout == "descriptive" and k.supplied
                 else "invalid"} for k in self.keys]
        report = score(self.root, self.recording("directions", rows))["first"]
        for group in report["paired"].values():
            self.assertEqual(group["layout_supplied"]["all_scheduled"]["gain_pp"], 100)
            self.assertEqual(group["layout_withheld"]["all_scheduled"]["gain_pp"], 0)
            self.assertEqual(group["policy_supplied_minus_withheld"]["all_scheduled"]["gain_pp"], 50)
            self.assertEqual(group["guidance_supplied"]["all_scheduled"]["gain_pp"], 0)
