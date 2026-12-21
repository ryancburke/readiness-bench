"""Check public text crossings, coverage and local tokenizer receipts without loading weights."""

from collections import Counter, defaultdict
from itertools import product
import json

from ..artifacts import jsonl
from ..phase4c1.analysis import implied
from ..phase4c1.sample import draw, frame
from . import BASE, MODELS, PLAN, PROOF, REPO, TASKS, VIEWS, WORDS, require, sha
from .contrasts import index
from .panel import flip_columns


def mirror(text, key):
    """Derive a single expected mirror from archived bytes without rerendering the source."""
    lines = text.splitlines()
    if key["option_flip"]:
        prefix = "Return exactly one label from "
        require(lines[-1].startswith(prefix), "missing choices")
        lines[-1] = prefix + ", ".join(reversed(lines[-1][len(prefix):-1].split(", "))) + "."
    if key["mirror"]:
        if key["kind"] == "verified":
            return flip_columns("\n".join(lines), key["task"])
        j = next(j+1 for j, line in enumerate(lines) if line.startswith("Site | "))
        require({lines[j][0], lines[j+1][0]} == {"A", "B"}, "bad Site table")
        lines[j], lines[j+1] = lines[j+1], lines[j]
    return "\n".join(lines)


def audit(base, pairs):
    direct = index(base, pairs)
    old = {m["id"]: (m["prompt"], k) for m, k in base}
    groups, probes, per_unit = defaultdict(set), {}, Counter()
    require(len({m["prompt"] for m, _ in base + pairs}) == len(base)+len(pairs), "repeated prompt")
    require(len({m["id"] for m, _ in base + pairs}) == len(base)+len(pairs), "repeated request")
    require(Counter(k["family"] for _, k in pairs) == PLAN["extra_per_model"], "unequal coverage")
    for m, k in pairs:
        t, i, s, v = k["task"], k["site"], k["state"], k["view"]
        require(set(m) == {"prompt", "id"} and m["id"] == k["id"] ==
                sha((PLAN["version"] + "\n" + m["prompt"]).encode())[:32], "prompt binding")
        require(frame()[t, i]["block"] == k["block"] and i in draw()["selected"][t], "changed sample")
        per_unit[f"{t}/{i}"] += 1
        if k["family"].endswith("_order"):
            token = k["core_anchor"]
            prompt, prior = old[token]
            require(all(k[f] == prior[f] for f in ("task", "site", "state", "inventory", "kind", "worlds",
                                                   "expected", "wording", "view")), "changed mirror")
            require(k["order"] == (prior["order"][::-1] if k["option_flip"] else prior["order"])
                    and m["prompt"] == mirror(prompt, k), "mirror changed unrelated content")
            groups[token].add((k["mirror"], k["option_flip"]))
        elif k["family"] != "direct":
            kind = k["family"]
            token = t, i, s, v, kind
            require(token not in probes and kind == k["kind"] and k["wording"] is None, "duplicate probe")
            reference, key = direct[t, i, s, v, "original"]
            require(key["inventory"] == k["inventory"] and key["worlds"] == k["worlds"]
                    and reference.split("\nRecords Table\n")[1].splitlines()[:-1] ==
                    m["prompt"].split("\nRecords Table\n")[1].splitlines()[:-1], "probe evidence mismatch")
            probes[token] = k["expected"]
    expected = {p["id"] for p, k in base if k["kind"] == "verified" or
                (k["kind"] == "direct" and k["task"] == "allocation" and k["state"] in PLAN["site_order"])}
    require(groups.keys() == expected and all(x == {(True, False), (False, True), (True, True)}
                                             for x in groups.values()), "incomplete order crossing")
    wanted = {(t, i, s, v, kind) for kind in ("authority", "amounts") for t in TASKS
              for i, s, v in product(draw()["selected"][t], PLAN[kind][t], VIEWS)}
    require(probes.keys() == wanted, "lost component")
    cell_counts = defaultdict(Counter)
    paired = Counter()
    for (t, i, s, v, word), (text, k) in direct.items():
        first, original = direct[t, i, s, "L2", "original"]
        require(k["worlds"] == original["worlds"] and k["expected"] == original["expected"]
                and k["inventory"] == original["inventory"] and text.split("\nRecords Table\n")[1]
                == first.split("\nRecords Table\n")[1], "changed records or action across views")
        require(text.splitlines()[0] == BASE["questions"][t][WORDS.index(word)]
                and text.split("\n", 1)[1] == direct[t, i, s, v, "original"][0].split("\n", 1)[1],
                "wording mismatch")
        if (v, word) == ("L2", "original"):
            cell_counts[k["block"] + "/" + s][k["expected"]] += 1
        if word == "original" and s in PLAN["authority"][t] and s in PLAN["amounts"][t]:
            a, n = [probes[t, i, s, v, kind] for kind in ("authority", "amounts")]
            require(implied(t, a, n) == k["expected"], "intermediate decision differs")
            paired[t] += 1
    # Include zero-count labels instead of silently reporting just populated strata.
    for name, counts in cell_counts.items():
        labels = ["A", "B", "INSUFFICIENT"] if name.split("/")[0] in BASE["blocks"]["anchor"] else [
            "A", "B", "NONE", "REVIEW"]
        for label in labels:
            counts[label] += 0
        require(counts.total() == 6, "missing unit in state")
    return dict(per_unit=per_unit, original=len(base), supplement=len(pairs), order_factorials=len(groups),
                components=len(probes), paired_component_checks=paired, labels_by_block_state=cell_counts,
                original_states=168, extra_states=len(direct)//4-168,
                shared_schedule_sha256=sha(jsonl(m for m, _ in pairs)))


def budget(pairs):
    digest = sha(jsonl(m for m, _ in pairs))
    models = {}
    cap = BASE["proposed"]["context"]
    reserve = BASE["proposed"]["output_reserve"]
    for model in MODELS:
        token = json.loads((PROOF / f"tokens-{model}.json").read_bytes())
        worker = json.loads((REPO/BASE["models"][model]["source"]).read_bytes())["worker"]
        require(token["public_sha256"] == digest and token["model"] == model
                and token["tokenizer_sha256"] == worker["files_sha256"]["tokenizer.json"]
                and token["version"] == worker["runtime"]["tokenizers"], "token receipt drift")
        sizes, direct = defaultdict(list), {}
        for (m, k), (length, first, last) in zip(pairs, token["rows"], strict=True):
            require(0 < first < last < length <= cap-reserve, "bad input length or offset")
            sizes[k["family"]].append(length)
            if k["family"] == "direct":
                direct[k["task"], k["site"], k["state"], k["view"], k["wording"]] = (length, first, last)
        shifts = defaultdict(set)
        for (t, i, s, v, w), x in direct.items():
            for kind, a, b in (("view", "L4", w), ("wording", v, "alternate")):
                if (a, b) != (v, w):
                    y = direct[t, i, s, a, b]
                    shifts[t+"/"+kind].add(tuple(j-h for h, j in zip(x, y, strict=True)))
        models[model] = dict(count=len(token["rows"]), max_input=max(map(max, sizes.values())),
                             range_by_family={f: [min(x), max(x)] for f, x in sizes.items()},
                             shifts={k: sorted(v) for k, v in shifts.items()},
                             token_stream_sha256=token["token_stream_sha256"])
    return dict(models=models, context=cap, reserve=reserve, public_sha256=digest, model_calls=0,
                max_input=max(row["max_input"] for row in models.values()),
                shift_order=["length", "records_start", "directive_start"], memory="unverified")
