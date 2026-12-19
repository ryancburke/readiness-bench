"""Independent arithmetic and design checks from the model-visible strings."""

import json
import unittest
from collections import Counter
from decimal import Decimal
from itertools import product

from readiness_bench.phase3d.design import CELLS, EXTRA
from readiness_bench.phase3d.panel import PUBLIC, QUESTION, build, fingerprints, pin


def read(text: str):
    """Reconstruct every line and every displayed rate without the private key."""
    lines = text.splitlines()
    codes = dict(p.split("=") for p in lines[5].removeprefix("Field key: ").split())

    def rows(name, n):
        i = lines.index(name)
        headers = [codes.get(k, k) for k in lines[i+1].split()]
        return [dict(zip(headers, line.split(), strict=True)) for line in lines[i+2:i+2+n]]

    assignments = rows("Assignments", 4)
    runs = rows("Runs", 6)
    rates = rows("Rates", 2)
    if {r["line"] for r in rates} != {"A", "B"}:
        raise ValueError("incomplete rates")
    for run in runs:
        [line] = [r["line"] for r in assignments if r["meter"] == run["meter"]
                  and int(run["day"]) in range(int(r["start"]), int(r["end"]))]
        if run["line"] not in (line, "?"):
            raise ValueError("invalid derived line")
        run["line"] = line
    winners = {}
    for rule in ("ALL", "NORMAL"):
        kg, energy = Counter(), Counter()
        for row in runs:
            if rule == "ALL" or row["type"] == "normal":
                kg[row["line"]] += int(row["kg"])
                energy[row["line"]] += int(row["kWh"])
        x = {l: Decimal(energy[l]) / kg[l] for l in "AB"}
        for r in rates:
            if r[rule] != "rate_not_calculated_yet" and abs(Decimal(r[rule]) - x[r["line"]]) > Decimal("0.0005"):
                raise ValueError("invalid derived rate")
        if round(x["A"], 3) == round(x["B"], 3):
            raise ValueError("tie after rounding")
        winners[rule] = max(x, key=x.get)
    rule = lines[-2].split()[-1].rstrip(".")
    answer = winners.get(rule, winners["ALL"] if len(set(winners.values())) == 1 else "INSUFFICIENT")
    options = lines[-1].split("from ")[1].split(".")[0]
    return answer, assignments[0]["line"], "".join(s[0] for s in options.split(", "))


class FixedQuestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        files = build()
        if fingerprints(files) != pin()["panel"]:
            raise ValueError("drift")
        cls.pairs = list(zip(map(json.loads, files[PUBLIC].splitlines()),
                             map(json.loads, files["private/key.jsonl"].splitlines()), strict=True))
        cls.items = {(k["site"], k["schema"], k["compute"], k["rule"], k["variant"]): p["prompt"]
                     for p, k in cls.pairs}

    def test_public_reconstruction(self):
        self.assertEqual(len(self.items), 1296)
        for p, k in self.pairs:
            self.assertEqual(set(p), {"call", "prompt", "prompt_sha256", "cap"})
            self.assertEqual(p["call"], k["call"])
            self.assertEqual(p["prompt"].splitlines()[0], QUESTION)
            self.assertEqual(read(p["prompt"]), (k["expected"], k["first"], k["order"]))
            self.assertEqual(p["prompt"].count("rate_not_calculated_yet"), 4 if k["compute"] != "rates" else 0)

    def test_one_factor_at_a_time(self):
        for (i, s, c, r, v), text in self.items.items():
            def changed(schema=s, compute=c, rule=r, variant=v):
                other = self.items[i, schema, compute, rule, variant].splitlines()
                return {n for n, (a, b) in enumerate(zip(text.splitlines(), other, strict=True)) if a != b}
            self.assertEqual(changed(schema="named" if s == "coded" else "coded"), {7, 13, 21})
            self.assertEqual(changed(rule="NORMAL" if r == "ALL" else "ALL"), {24})
            if c == "resolved":
                self.assertEqual(changed(compute="raw"), set(range(14, 20)))
                self.assertEqual(changed(compute="rates"), {22, 23})
            if v == "base" and i in EXTRA:
                self.assertEqual(changed(variant="options"), {25})
                self.assertEqual(changed(variant="evidence"), {8, 9, 10, 11, 22, 23})
                renamed = self.items[i, s, c, r, "entity"].splitlines()
                for n, line in enumerate(text.splitlines()):
                    swap = (8 <= n <= 11 or 22 <= n <= 23 or (14 <= n <= 19 and c != "raw"))
                    self.assertEqual(renamed[n], ({"A": "B", "B": "A"}[line[0]] + line[1:]) if swap else line)

    def test_policy_worlds_and_counterbalance(self):
        for s, c, r in CELLS:
            base = [k for _, k in self.pairs if (k["schema"], k["compute"], k["rule"], k["variant"])
                    == (s, c, r, "base")]
            self.assertEqual(len(base), 48)
            self.assertEqual(Counter(k["expected"] for k in base),
                             {"A": 12, "B": 12, "INSUFFICIENT": 24} if r == "UNKNOWN" else {"A": 24, "B": 24})
            grid = []
            for k in base:
                a, n = [read(self.items[k["site"], s, c, rule, "base"])[0] for rule in ("ALL", "NORMAL")]
                self.assertEqual(k["stratum"] == "stable", a == n)
                grid.append((k["order"], a, n, k["first"]))
            self.assertEqual(set(grid), set(product(("ABI", "AIB", "IAB", "BAI", "BIA", "IBA"), "AB", "AB", "AB")))
            self.assertEqual(len({t[1:] for i, t in zip(base, grid, strict=True) if i["site"] in EXTRA}), 8)
