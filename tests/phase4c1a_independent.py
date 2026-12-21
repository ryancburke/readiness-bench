"""Read all supplement and worksheet prompts before opening any key. No generator imports."""

from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from tests.phase4c1_independent import check, solve, summary_decision


def predict(text):
    if "\nRecords Table\n" in text:
        kind, expected, worlds = solve(text)
        return kind, expected, worlds, None
    lines = text.splitlines()
    energy = "kWh" in lines[0]
    width = 1 if energy else 2
    labels = ["A", "B"] if energy else ["A_eligible", "A_net", "B_eligible", "B_net"]
    header = lines[3].split()
    check(header[0] == "case" and header[1:] in (labels, labels[width:] + labels[:width]), "column labels")
    observations = []
    for j in range(4, len(lines) - 1):
        case, *parts = lines[j].split()
        lookup = dict(zip(header[1:], parts, strict=True))
        values = [lookup[f] for f in labels]
        observations.append(values)
        lines[j] = " ".join([case, *values])
    lines[3] = "case " + " ".join(labels)
    return "verified", summary_decision("\n".join(lines)), None, observations


def compare(prediction, key):
    kind, expected, worlds, displayed = prediction
    check((kind, expected) == (key["kind"], key["expected"]), "visible answer differs")
    if worlds is not None:
        check(worlds == key["worlds"], "possible worlds disagree")
        return
    for values, world in zip(displayed, key["worlds"], strict=True):
        if "a_kwh" in world:
            for site, value in zip("ab", values, strict=True):
                exact = Decimal(world[site + "_kwh"]) / world[site + "_kg"]
                check(Decimal(value) == exact.quantize(Decimal("0.00000001")), "wrong rate")
        else:
            for index, site in ((0, "A"), (2, "B")):
                check((values[index] == "YES") == (site in world["eligible"]), "wrong site flag")
                check(int(values[index+1])*10000 == world["net"][site], "wrong amount")


def recount(folder):
    check(__debug__, "run without optimisation")
    answers, readers, fingerprints = {}, {}, {}
    public = folder / "public/prompts.jsonl"
    for item in map(json.loads, public.read_bytes().splitlines()):
        check(set(item) == {"prompt", "id"} and item["id"] not in answers, "public envelope")
        answers[item["id"]] = predict(item["prompt"])
    for f in range(1, 5):
        path = folder / f"blind/form-{f}.md"
        reply = path.with_suffix(".jsonl")
        items = re.findall(r"## Item (\w+)\n\n~~~text\n(.*?)\n~~~", path.read_text(), re.S)
        check(len(items) == 16, "missing reader item")
        for (code, prompt), blank in zip(items, map(json.loads, reply.read_bytes().splitlines()), strict=True):
            check(code not in readers and blank.pop("code") == code and not any(blank.values()), "reader form")
            readers[code] = (f, predict(prompt))
    counts = Counter()
    for k in map(json.loads, (folder/"private/key.jsonl").read_bytes().splitlines()):
        compare(answers.pop(k["id"]), k)
        counts[k["family"]] += 1
    for k in json.loads((folder/"private/readers.json").read_bytes()):
        f, pred = readers.pop(k["code"])
        check(f == k["form"], "reader assignment")
        compare(pred, k)
    check(counts.total() == 2688 and not answers and not readers, "missing predictions")
    for p in (public, folder/"private/key.jsonl", folder/"private/readers.json", *sorted((folder/"blind").iterdir())):
        fingerprints[p.relative_to(folder).as_posix()] = sha256(p.read_bytes()).hexdigest()
    return dict(checked=counts, blind=64, model_calls=0, human_responses=0, files=fingerprints)


if __name__ == "__main__":
    print(json.dumps(recount(Path(sys.argv[1])), indent=2, sort_keys=True))
