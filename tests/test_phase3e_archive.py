"""Re-score the local Gemma archives against both unchanged Qwen baselines."""

import json
import shutil
import unittest
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from readiness_bench.comparison.archive import digest
from readiness_bench.experiment.pilot import sha
from readiness_bench.phase3d.panel import verify_panel
from readiness_bench.phase3e.__main__ import stage
from readiness_bench.phase3e.archive import audit, compare_archives
from readiness_bench.phase3e.dispatch import public
from tests.test_phase3d_evidence import read

DOCS = Path(__file__).resolve().parents[1] / "docs"
QWEN = DOCS / "phase3d-evidence"
GEMMA = DOCS / "phase3e-evidence"
CONTROLS = "79d6e23e7063a2b9ecec24312ec74e4247e245d38c4be0da63e36662b5d0f464"
PANEL = "8055b1a8953ff9e2404d8cc755fcd099ed0e19dbd6494b8563851ea383bd372a"


def load(path):
    return json.loads(path.read_bytes())


class GemmaArchives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / "pilot"
        cls.public = Path(temp.name) / "public"
        verify_panel(cls.root, create=True)
        stage(cls.root, cls.public)

    def test_controls(self):
        self.assertEqual(digest(GEMMA / "interface"), CONTROLS)
        score, rows = audit(self.public, "interface", GEMMA / "interface")
        self.assertTrue(score["last_32_pass"])
        self.assertEqual(score["calibration"]["last-32"]["groups"]["ratio"]["correct"], 1)
        self.assertEqual(score["calibration"]["json-32"]["valid"], 3)
        self.assertEqual(score["swap"]["decisive"]["consistent"], 1)
        self.assertEqual(score["swap"]["decisive"]["both_correct"], 0)
        self.assertEqual(score["swap"]["ambiguous"]["unsupported"], 4)
        self.assertEqual(score["swap"]["review_triggers"], ["fewer_than_three_consistent"])
        self.assertEqual(len(rows), 72)
        self.assertEqual(sum(r["raw"]["response"]["text"].startswith("```json") for r in rows), 9)

    def test_native_prompt_identity_and_budget(self):
        for block, prior in (("interface", DOCS / "phase3b-evidence/interface"), ("panel", QWEN / "14b")):
            current = load(GEMMA / block / "run.json")
            self.assertEqual(current["schedule_sha256"], load(prior / "run.json")["schedule_sha256"])
            self.assertEqual(current["worker"]["stop_ids"], [1, 106])
            self.assertEqual(current["sampling"], "greedy")
            for c, item in zip(public(self.public, block), current["inputs"], strict=True):
                chat = "<bos><start_of_turn>user\n" + c["prompt"] + "<end_of_turn>\n<start_of_turn>model\n"
                self.assertEqual(sha(chat.encode()), item["chat_sha256"])
                self.assertLessEqual(item["input_tokens"] + c["cap"], 2048)

    def test_independent_scoring_and_token_deltas(self):
        self.assertEqual(digest(GEMMA / "panel"), PANEL)
        score, rows = audit(self.root, "panel", GEMMA / "panel")
        self.assertEqual(score["usage"]["states"], {"completed": 1296})
        keys = map(json.loads, (self.root / "private/key.jsonl").read_bytes().splitlines())
        lengths, counts = defaultdict(set), Counter()
        for p, k, row in zip(public(self.public, "panel"), keys, rows, strict=True):
            self.assertEqual(row["retry_history"], [])
            raw = row["raw"]["response"]
            answer = raw["text"].strip(" \t\r\n")
            expected, _, _ = read(p["prompt"])
            cell = ".".join([k["schema"], k["compute"], k["rule"]])
            counts[cell, k["variant"]] += int(expected == answer)
            change = int(k["rule"] == "UNKNOWN") - 4 * int(k["compute"] == "rates")
            lengths[k["site"]].add(row["raw"]["input_tokens"] - change)
        self.assertEqual(len(lengths), 48)
        self.assertTrue(all(len(widths) == 1 for widths in lengths.values()))
        for (cell, variant), n in counts.items():
            group = score["base"][cell] if variant == "base" else score["matched_eight"][cell][variant]
            self.assertEqual(n, group["correct"])

    def test_paired_contrast_directions(self):
        result = compare_archives(self.root, GEMMA, QWEN, self.public)
        self.assertEqual(result, load(GEMMA / "comparison.json"))
        prior = load(QWEN / "comparison.json")["contrasts_pp"]
        gemma = load(GEMMA / "panel/score.json")["base"]
        for model in ("4b", "14b"):
            cols = result["comparisons"][model]["contrasts_pp"]
            self.assertEqual(len(cols), 43)
            other = load(QWEN / model / "score.json")["base"]
            for name in gemma:
                diff = gemma[name]["correct"] - other[name]["correct"]
                self.assertEqual(cols[f"{name}.gemma-{model}"]["estimate"], round(100 * diff / 48, 6))
            for name in ("rates-raw", "resolved-raw", "named-coded", "supplied-unknown"):
                self.assertEqual(cols[f"{name}.{model}"], prior[f"{name}.{model}"])
                delta = cols[f"{name}.{model}"]["estimate"] - cols[f"{name}.gemma"]["estimate"]
                self.assertAlmostEqual(cols[f"{name}.interaction"]["estimate"], delta, places=5)
            raw = sum(gemma[f"coded.raw.{r}"]["correct"] for r in ("ALL", "NORMAL"))
            rates = sum(other[f"named.rates.{r}"]["correct"] for r in ("ALL", "NORMAL"))
            self.assertEqual(cols["substitution"]["estimate"], round(100 * (raw - rates) / 96, 6))

    def test_where_the_gains_came_from(self):
        keys = map(json.loads, (self.root / "private/key.jsonl").read_bytes().splitlines())
        replies = map(json.loads, (GEMMA / "panel/responses.jsonl").read_bytes().splitlines())
        outcomes = {}
        for key, row in zip(keys, replies, strict=True):
            if key["variant"] != "base" or key["rule"] == "UNKNOWN":
                continue
            action = row["raw"]["response"]["text"].strip(" \t\r\n")
            self.assertIn(action, ("A", "B", "INSUFFICIENT"))
            state = "correct" if action == key["expected"] else "defer" if action == "INSUFFICIENT" else "wrong"
            outcomes[key["site"], key["rule"], key["schema"], key["compute"]] = state
        self.assertEqual(len(outcomes), 576)
        rates = Counter((state, outcomes[i, rule, sc, "rates"])
                        for (i, rule, sc, c), state in outcomes.items() if c == "raw")
        self.assertEqual(rates, {("correct", "correct"): 71, ("correct", "wrong"): 14,
                                 ("wrong", "correct"): 21, ("wrong", "wrong"): 43,
                                 ("defer", "correct"): 25, ("defer", "wrong"): 18})
        named = Counter((state, outcomes[i, rule, "named", c])
                        for (i, rule, sc, c), state in outcomes.items() if sc == "coded")
        self.assertEqual(named["defer", "correct"], 30)
        self.assertEqual(named["defer", "wrong"], 22)
        self.assertEqual(named["wrong", "correct"] - named["correct", "wrong"], 6)
        score = load(GEMMA / "panel/score.json")
        worlds = [w["reversal"] for w in score["worlds"].values()]
        self.assertEqual(sum(w["both_known_correct"] for w in worlds), 7)
        self.assertEqual(sum(w["all_three_correct"] for w in worlds), 1)
        self.assertEqual(sum(w["unknown"]["outcomes"]["unsupported_choice"] for w in worlds), 99)

    def test_reject_modified_recording(self):
        with TemporaryDirectory() as temp:
            path = shutil.copytree(GEMMA / "interface", Path(temp) / "archive")
            with (path / "responses.jsonl").open("ab") as stream:
                stream.write(b"\n")
            with self.assertRaisesRegex(ValueError, "digest"):
                audit(self.public, "interface", path)
