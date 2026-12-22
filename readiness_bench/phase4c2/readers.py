"""Audit anonymous worksheet coverage without grading comprehension or storing free text."""

from collections import Counter
import json
from pathlib import Path
import re

from . import require, sha


def unique(pairs):
    require(len(pairs) == len(dict(pairs)), "duplicate worksheet field")
    return dict(pairs)


def coverage(files, folder: Path | None = None):
    versions = ("original", "supplement")
    units = {(k["task"], k["site"]) for k in map(json.loads, files["private/key.jsonl"].splitlines())}
    lookup, counts, flags = {}, Counter(), []
    for version in versions:
        keys = json.loads(files[f"private/{version}-readers.json"])
        readers = {(k["task"], k["site"]) for k in keys}
        require(not units.intersection(readers), "reader/study overlap")
        units.update(readers)
        for k in keys:
            code = k["code"]
            require(code not in lookup, "reader code reused")
            lookup[code] = k
            counts[version + "/" + str(k["form"])] = 0

    submitted, fingerprints = set(), {}
    if folder is not None:
        require(folder.is_dir() and not folder.is_symlink(), "invalid returns directory")
        for path in sorted(folder.iterdir()):
            hit = re.fullmatch(r"r([0-9]{3})-(original|supplement)-([1-4])\.jsonl", path.name)
            require(hit and path.is_file() and not path.is_symlink(), "unexpected worksheet path")
            number, version, form = hit.groups()
            require(int(number) > 0 and (number, version) not in submitted, "duplicate reader or invalid code")
            submitted.add((number, version))
            form_id = version + "/" + form
            if (int(number)-1) % 4 + 1 != int(form):
                flags.append([path.name, "assignment_deviation"])
            raw = path.read_bytes()
            fingerprints[path.name] = sha(raw)
            blanks = files[f"blind/{version}/form-{form}.jsonl"]
            template = {row["code"]: row for row in map(json.loads, blanks.splitlines())}
            answer, goal = ("decision","goal") if version == "original" else ("answer","objective")
            complete = True
            for line in raw.splitlines():
                row = json.loads(line, object_pairs_hook=unique)
                require(type(row) is dict and type(row.get("code")) is str and row["code"] in template,
                        "wrong form or duplicate item")
                code = row["code"]
                require(row.keys() == template.pop(code).keys() and all(
                    type(v) is str for f, v in row.items() if f != "ambiguous") and
                    (row["ambiguous"] is None or type(row["ambiguous"]) is bool), "bad return fields")
                key = lookup[code]
                fields = [answer, goal, "units", "authority", "defer_when"]
                if key.get("kind") in ("amounts","authority","verified"):
                    fields.append("field_meanings")
                if any(not row[f].strip() for f in fields) or row["ambiguous"] is None:
                    flags.append([path.name, code, "incomplete"])
                    complete = False
                if row["ambiguous"]:
                    flags.append([path.name, code, "ambiguity"])
                if row[answer].strip() and row[answer].strip() != key["expected"]:
                    flags.append([path.name, code, "response_differs"])
            for code in sorted(template):
                flags.append([path.name, code, "omitted"])
            counts[form_id] += int(complete and not template)
    return dict(returns=len(submitted), fingerprints=fingerprints, complete_by_form=counts,
                below_target=[v for v in counts if counts[v] < 2], flags=flags,
                judgement="independent_review_required", inference_authorized=False)
