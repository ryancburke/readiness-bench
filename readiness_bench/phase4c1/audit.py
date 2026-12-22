"""Verify the display crossing, report visible position effects and keep every token receipt."""

from collections import Counter, defaultdict
from itertools import product
import json

from ..artifacts import jsonl
from . import MODELS, PLAN, PROOF, REPO, TASKS, VIEWS, WORDS, require, sha
from .layout import presentations
from .sample import draw, frame, layout


def cells(pairs):
    groups = defaultdict(dict)
    for m, k in pairs:
        require(set(m) == {"prompt", "id"} and m["id"] == k["id"]
                and m["id"] == sha((PLAN["version"] + "\n" + m["prompt"]).encode())[:32], "input drift")
        group = groups[k["task"], k["site"], k["state"]]
        index = (k["kind"], k["view"], k["wording"])
        require(index not in group, "duplicate condition")
        group[index] = (m["prompt"], k)
    return groups


def shortcuts(pairs):
    """First Site compared with the key. Compute before and after the documented correction."""
    before = layout("allocation")
    by_block = defaultdict(lambda: defaultdict(Counter))
    changes = set()
    for msg, key in pairs:
        if (key["task"], key["kind"], key["view"], key["wording"]) != ("allocation","direct","L2","original"):
            continue
        rows = msg["prompt"].split("\nSite | ")[1].splitlines()[1:3]
        sites = [row.split()[0] for row in rows]
        changed = key["reverse"] != before[key["site"]]["reverse"]
        if changed:
            changes.add(key["site"])
        require(sorted(sites) == ["A", "B"], "bad site rows")
        out = by_block[key["block"]][key["state"]]
        out["total"] += 1
        out["locked"] += int(sites[int(changed)] == key["expected"])
        out["revised"] += int(sites[0] == key["expected"])
    require(sum(s["covered"]["locked"] for s in by_block.values()) == 10 and
            sum(s["covered"]["revised"] for s in by_block.values()) == 6, "unverified layout correction")
    return dict(by_block=by_block, changed_sites=sorted(changes))


def design(pairs):
    configs = presentations()
    groups = cells(pairs)
    expected = {(t, i, s) for t in TASKS for i in draw()["selected"][t] for s in PLAN["states"][t]}
    require(set(groups) == expected and len(pairs) == len({p["id"] for p, k in pairs}) == 816, "selected subset changed")
    result = {}
    for task in TASKS:
        blocks = {}
        for b in PLAN["blocks"][task]:
            ids = [i for i in configs[task] if frame()[task, i]["block"] == b]
            rows = [frame()[task, i] for i in ids]
            require(len(ids) == 6 and sum(configs[task][i]["reverse"] for i in ids) == 3, "block imbalance")
            if task == "anchor":
                require(sum(r["pair"][0] != r["pair"][1] for r in rows) == 3, "missing reversals")
                fields = dict(pairs=Counter(r["pair"] for r in rows), basis=Counter(r["basis"] for r in rows),
                              gaps=[Counter(r["gaps"][n] for r in rows) for n in range(2)])
            else:
                fields = dict(bands=Counter(r["band"] for r in rows), high=Counter(r["high"] for r in rows))
            blocks[b] = dict(units=ids, **fields)
        audit = {}
        for state in PLAN["states"][task]:
            actions, positions, reverse, order = Counter(), Counter(), Counter(), Counter()
            for i, config in configs[task].items():
                group = groups[task, i, state]
                wanted = {("direct", v, w) for v, w in product(VIEWS, WORDS)}
                if config["diagnostic"] == state:
                    wanted.update((k, v, None) for k, v in product(("amounts", "authority"), VIEWS))
                    wanted.update(("verified", None, w) for w in WORDS)
                require(set(group) == wanted, "missing or conditional diagnostics")
                orig, key = group["direct","L2","original"]
                for (kind, v, w), (prompt, other) in group.items():
                    require(all(key[f] == other[f] for f in ("inventory","worlds","order","reverse","block")),
                            "mismatched evidence")
                    if kind != "direct":
                        continue
                    require(key["expected"] == other["expected"] and
                            prompt.split("\nRecords Table\n")[1] == orig.split("\nRecords Table\n")[1],
                            "changed body, options or action")
                    require(prompt.splitlines()[0] == PLAN["questions"][task][WORDS.index(w)] and
                            prompt.split("\n",1)[1] == group["direct", v, "original"][0].split("\n",1)[1],
                            "wording affected more than the question")
                label = key["expected"]
                actions[label] += 1
                positions[1 + key["order"].index(label)] += 1
                reverse[f'{label}/{"reversed" if key["reverse"] else "original"}'] += 1
                order[" ".join(key["order"])] += 1
            require(len(positions) == len(order) and set(positions.values()) == set(order.values()),
                    "wrong answer positions")
            require(set(order.values()) == {4 if task == "anchor" else 3}, "unequal option exposure")
            audit[state] = dict(targets=actions, target_positions=positions, target_by_orientation=reverse,
                                option_sequences=order)
        totals = Counter()
        for item in audit.values():
            totals.update(item["target_positions"])
        require(set(totals.values()) == {24}, "overall position imbalance")
        result[task] = dict(blocks=blocks, layout=configs[task], by_state=audit, positions=totals,
                            diagnostic_states=Counter(c["diagnostic"] for c in configs[task].values()))
    return dict(tasks=result, allocation_first_site=shortcuts(pairs), per_configuration=len(pairs),
                prospective_slots={k: v for k, v in PLAN["proposed"].items() if k in ("direct","diagnostics")},
                sample_sha256=sha((PROOF / "draw.json").read_bytes()))


def budget(pairs):
    public = sha(jsonl(m for m, k in pairs))
    result = {}
    limit = PLAN["proposed"]["context"] - PLAN["proposed"]["output_reserve"]
    for model in MODELS:
        w = json.loads((REPO / PLAN["models"][model]["source"]).read_bytes())["worker"]
        receipt = json.loads((PROOF / f"tokens-{model}.json").read_bytes())
        require(receipt["model"] == model and receipt["public_sha256"] == public and
                receipt["version"] == w["runtime"]["tokenizers"] and
                receipt["tokenizer_sha256"] == w["files_sha256"]["tokenizer.json"], "token receipt mismatch")
        index, sizes, changes = {}, defaultdict(list), defaultdict(list)
        for (msg, k), row in zip(pairs, receipt["rows"], strict=True):
            n, start, end = row
            require(0 < start < end < n <= limit, "overflow or missing token offsets")
            sizes[k["kind"]].append(n)
            if k["kind"] == "direct":
                index[k["task"], k["site"], k["state"], k["view"], k["wording"]] = row
        for (t, i, s, v, word), x in index.items():
            for kind, a, b in (("L4-L2", "L4", word), ("alternate-original", v, "alternate")):
                if (a,b) == (v,word):
                    continue
                y = index[t, i, s, a, b]
                changes[t+"/"+kind].append(tuple(q-p for p,q in zip(x,y,strict=True)))
        result[model] = dict(count=len(receipt["rows"]), max_input=max(map(max,sizes.values())),
                             range_by_kind={k: [min(x), max(x)] for k, x in sizes.items()},
                             token_stream_sha256=receipt["token_stream_sha256"],
                             paired_changes={name: sorted(set(vals)) for name, vals in changes.items()})
    return dict(public_sha256=public, models=result, input_limit=limit, context=PLAN["proposed"]["context"],
                change_columns=["length", "records_start", "directive_start"],
                template_check="offline_tokenizer_only", memory_check="pending", model_calls=0)
