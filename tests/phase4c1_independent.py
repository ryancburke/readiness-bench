"""Visible-text recount. Compute predictions before opening any evaluator file."""

import json
import re
import sys
from collections import Counter
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from tests.phase4a3_independent import energy, portfolio, read


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def summary_decision(text):
    lines = text.splitlines()
    energy_case = "kWh" in lines[0]
    choices = set()
    for i, row in enumerate(lines[4:-1], 1):
        index, *values = row.split()
        check(int(index) == i, "case sequence")
        if energy_case:
            a, b = map(Decimal, values)
            check(a != b, "rounded tie")
            choices.add("A" if a > b else "B")
        else:
            yes_a, a, yes_b, b = values
            check({yes_a, yes_b} <= {"YES", "NO"}, "coverage flag")
            net = [int(a) if yes_a == "YES" else 0, int(b) if yes_b == "YES" else 0]
            choices.add("NONE" if max(net) <= 0 else "REVIEW" if net[0] == net[1]
                        else "AB"[net.index(max(net))])
    check(choices, "no cases")
    return choices.pop() if len(choices) == 1 else "INSUFFICIENT" if energy_case else "REVIEW"


def solve(text):
    if "\nRecords Table\n" not in text:
        return "verified", summary_decision(text), None
    data, question = read(text)
    is_energy = "Run" in data
    winner, worlds, auth = (energy if is_energy else portfolio)(data, question)
    if question.startswith(("Which policy governs,", "Is the primary asset")):
        if is_energy:
            answer = auth + " " + worlds[0]["basis"]
        else:
            def coverage(s):
                flags = {s in w["eligible"] for w in worlds}
                return "UNKNOWN" if len(flags) > 1 else "YES" if True in flags else "NO"
            answer = coverage("A") + " " + coverage("B")
        return "authority", answer, worlds
    if question.startswith(("What are the certified", "What is the net benefit")):
        if is_energy:
            # Remove live notices to admit both inclusion rules from the visible runs.
            data["Notice"] = []
            _, both, _ = energy(data, question)
            check([w["rule"] for w in both] == ["ALL", "NORMAL"], "policy order")
            numbers = [w[f] for w in both for f in ("a_kwh", "a_kg", "b_kwh", "b_kg")]
        else:
            amounts = worlds[0]["net"]
            check(all(n % 10000 == 0 for n in amounts.values()), "fractional pound")
            numbers = [amounts[s] // 10000 for s in "AB"]
        return "amounts", " ".join(map(str, numbers)), worlds
    if is_energy:
        check("higher official" in question or "numerically greater" in question, "direction changed")
    else:
        check("single investigation slot" in question and "maximise expected net benefit" in question,
              "allocation goal changed")
    return "direct", winner, worlds


def recount(folder):
    check(__debug__, "independent checks require assertions")
    raw = (folder / "public/prompts.jsonl").read_bytes()
    predictions, forms, displays = {}, {}, {}
    for item in map(json.loads, raw.splitlines()):
        check(set(item) == {"prompt", "id"} and item["id"] not in predictions, "invalid envelope")
        predictions[item["id"]] = solve(item["prompt"])
        if predictions[item["id"]][0] == "verified":
            displays[item["id"]] = [line.split()[1:] for line in item["prompt"].splitlines()[4:-1]]
    for f in range(1, 5):
        text = (folder / f"blind/form-{f}.md").read_text()
        for code, prompt in re.findall(r"## Item (\w+)\n\n~~~text\n(.*?)\n~~~", text, re.S):
            check(code not in forms, "duplicate item")
            forms[code] = solve(prompt)[1]
    check(len(predictions) == 816 and len(forms) == 48, "missing questions")
    keys = (folder / "private/key.jsonl").read_bytes()
    counts = Counter()
    for k in map(json.loads, keys.splitlines()):
        kind, expected, worlds = predictions.pop(k["id"])
        check((kind, expected) == (k["kind"], k["expected"]), "answer mismatch")
        if worlds is not None:
            check(worlds == k["worlds"], "admissible outcomes differ")
        else:
            for row, w in zip(displays.pop(k["id"]), k["worlds"], strict=True):
                if "a_kg" in w:
                    for value, site in zip(row, "ab", strict=True):
                        exact = Decimal(w[site + "_kwh"]) / w[site + "_kg"]
                        check(abs(Decimal(value) - exact) <= Decimal("0.000000005"), "rate display changed")
                else:
                    for pos, site in ((0,"A"),(2,"B")):
                        check((row[pos] == "YES") == (site in w["eligible"]), "coverage display changed")
                        check(10000 * int(row[pos+1]) == w["net"][site], "benefit display changed")
        counts[kind] += 1
    for k in json.loads((folder / "private/readers.json").read_bytes()):
        check(forms.pop(k["code"]) == k["expected"], "reader key mismatch")
    check(not predictions and not forms and not displays, "missing keys")
    return dict(public_sha256=sha256(raw).hexdigest(), keys_sha256=sha256(keys).hexdigest(),
                checked=counts, blind_questions=48, model_calls=0, human_responses=0)


if __name__ == "__main__":
    print(json.dumps(recount(Path(sys.argv[1])), sort_keys=True, indent=2))
