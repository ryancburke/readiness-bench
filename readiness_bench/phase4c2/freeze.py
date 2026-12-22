"""Reproduce the two parent archives, then take a fixed ordered projection."""

from collections import Counter
import json

from ..artifacts import json_bytes, jsonl
from ..phase4c1.__main__ import package as original_package
from ..phase4c1a.__main__ import package as supplement_package
from ..phase4c1a.panel import PRIVATE, PUBLIC
from . import LIMITS, MODELS, N, PLAN, REPO, ROOT, TOTAL, check_lock, require, sha

SLOTS = "plan/slots.jsonl"
SNAPSHOTS = "plan/snapshots.json"


def rank(value):
    return sha((PLAN["order_seed"] + "/" + str(value)).encode())


def group(key):
    if "family" not in key:
        return "original"
    if key["family"] in PLAN["order_families"]:
        return key["family"]
    if key["state"] in PLAN["focus"][key["task"]]:
        return "certification" if key["task"] == "anchor" else "installation"
    return None


def source(phase, build):
    files, decision = build()
    proof = REPO / "docs" / (phase + "-evidence")
    for f in ("manifest.json", "decision.json", "budget.json"):
        require(files[f] == (proof/f).read_bytes(), "parent changed " + f)
    require(not decision["inference_authorized"] and decision["generation_budget"] == 0, "parent hold")
    if phase == "phase4c1a":
        require(decision["control_checks"]["problems"] ==
                ["direct/installation/holder", "chain/installation/holder"]
                and decision["previous_pair"] == "failed_hold", "prior holds changed")
    rows = list(zip(*(map(json.loads, files[p].splitlines()) for p in (PUBLIC, PRIVATE)), strict=True))
    tokens = {}
    for model in MODELS:
        r = json.loads((proof/f"tokens-{model}.json").read_bytes())
        require(r["public_sha256"] == sha(files[PUBLIC]) and len(r["rows"]) == len(rows)
                and model == r["model"], "misaligned native input receipt")
        tokens[model] = r["rows"]
    retained = {}
    for j, (msg, key) in enumerate(rows):
        require(set(msg) == {"prompt", "id"} and msg["id"] == key["id"], "input separation")
        if group(key):
            retained[msg["id"]] = (msg, key, phase, j, {m: tokens[m][j] for m in MODELS})
    return retained, files


def snapshots():
    result = {}
    for m in MODELS:
        spec = PLAN["models"][m]
        raw = (REPO / spec["source"]).read_bytes()
        worker = json.loads(raw)["worker"]
        require(sha(raw) == spec["sha256"] and all(worker[f] == spec[f] for f in ("model","revision","precision"))
                and worker["runtime"]["mlx-lm"] == spec["mlx_lm"] and spec["thinking"] is False,
                "historical identity drift")
        result[m] = {**spec, **{f: worker[f] for f in ("runtime", "worker_python", "stop_ids", "files_sha256")}}
    return result


def wrapped(text, model):
    # Reconstruct the frozen input string only. Actual token IDs require later native verification.
    if model == "gemma":
        return "<bos><start_of_turn>user\n" + text + "<end_of_turn>\n<start_of_turn>model\n"
    turn = "<|im_start|>user\n" + text + "<|im_end|>\n<|im_start|>assistant\n"
    return turn + ("<think>\n\n</think>\n\n" if model in ("14b", "9b") else "")


def build():
    check_lock()
    core, first = source("phase4c1", original_package)
    extra, second = source("phase4c1a", supplement_package)
    ids = (ROOT / "ids.txt").read_text().splitlines()
    require(len(core) == 816 and len(extra) == 1248 and len(set(ids)) == len(ids) == N
            and not core.keys() & extra.keys() and tuple(sorted(MODELS, key=rank)) == MODELS, "panel size or order")
    queues = iter(core), iter(extra)
    require(ids == [next(queues[int(j >= 816)]) for j in sorted(range(N), key=rank)], "wrong interleaving")
    by_id = core | extra
    ordered = [by_id[i] for i in ids]
    require(len({m["prompt"] for m, *_ in ordered}) == N, "duplicate prompt")
    counts = Counter(group(k) for _, k, *_ in ordered)
    require(counts == PLAN["per_model"], "unexpected group")
    files = {PUBLIC: jsonl(x[0] for x in ordered), PRIVATE: jsonl(x[1] for x in ordered),
             SNAPSHOTS: json_bytes(snapshots(), pretty=True)}
    for name, archive in (("original", first), ("supplement", second)):
        files[f"private/{name}-readers.json"] = archive["private/readers.json"]
        for path, data in archive.items():
            if path.startswith("blind/"):
                files[f"blind/{name}/" + path.split("/")[1]] = data

    slots, budgets = [], {}
    for m in MODELS:
        sizes = []
        for msg, _, phase, j, tokens in ordered:
            length, start, end = tokens[m]
            require(0 < start < end < length <= LIMITS["context"]-LIMITS["max_output"], "invalid input size")
            text = msg["prompt"]
            slots.append(dict(slot=len(slots)+1, model=m, id=msg["id"], parent=phase, row=j+1,
                              prompt_sha256=sha(text.encode()), wrapped_sha256=sha(wrapped(text,m).encode()),
                              input_tokens=length, first_record=start, directive=end))
            sizes.append(length)
        require(sum(sizes) == PLAN["input_tokens"][m], "input budget drift")
        budgets[m] = dict(min_input=min(sizes), max_input=max(sizes), total_input=sum(sizes),
                          max_reserved=max(sizes)+LIMITS["max_output"])
    files[SLOTS] = jsonl(slots)
    require(len(slots) == TOTAL, "lost slots")
    summary = dict(per_model=counts, models=budgets, prompts=N, planned_slots=TOTAL, units=24,
                   input_tokens=sum(PLAN["input_tokens"].values()), ids_sha256=PLAN["ids_sha256"],
                   schedule_sha256=sha(files[SLOTS]), native_worker_verified=False, model_calls=0,
                   original_order_retained=True, supplement_relative_order_retained=True)
    files["design.json"] = json_bytes(summary, pretty=True)
    return files
