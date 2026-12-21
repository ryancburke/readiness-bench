"""Audit the fixed projection and MOCK arithmetic using parent files and the public-text reader."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from tests.phase4c1a_independent import compare, predict

REPO = Path(__file__).resolve().parents[1]
MODELS = ("14b","4b","9b","gemma")
PUBLIC, PRIVATE = "public/prompts.jsonl", "private/key.jsonl"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def rows(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def parent(root, name, target):
    folder = REPO / "docs" / (name+"-evidence")
    manifest = json.loads((folder/"manifest.json").read_bytes())
    version = "original" if name == "phase4c1" else "supplement"
    for filename, digest in manifest["files"].items():
        if filename.startswith("blind/"):
            assert sha((target/"blind"/version/Path(filename).name).read_bytes()) == digest
        elif filename == "private/readers.json":
            assert sha((target/"private"/(version+"-readers.json")).read_bytes()) == digest
        elif filename in (PUBLIC,PRIVATE):
            assert sha((root/filename).read_bytes()) == digest
    counts = {m: json.loads((folder/f"tokens-{m}.json").read_bytes())["rows"] for m in MODELS}
    keep = []
    for j,(message,k) in enumerate(zip(rows(root/PUBLIC),rows(root/PRIVATE),strict=True)):
        if version == "supplement" and not k["family"].endswith("_order"):
            if k["task"] == "anchor":
                if k["state"].split("_")[0] not in ("group","late","sham"):
                    continue
            elif k["state"] not in ("covered","lose_high","lose_low","lead","lead_loss"):
                continue
        keep.append((message,k,name,j+1,{m: counts[m][j] for m in MODELS}))
    return keep


def check_scores(root, keys, slots):
    journal = iter(rows(root/"mock/journal.jsonl"))
    report = json.loads((root/"mock/analysis.json").read_bytes())
    assert next(journal)["source"] == report["source"] == "MOCK_ONLY" and not report["empirical"]
    exact, core = {}, Counter()
    for pos, slot in enumerate(slots, 1):
        m, ident = slot["model"], slot["id"]
        arm = "mock"+str(MODELS.index(m)+1)
        reserve, reply = next(journal), next(journal)
        assert reserve == dict(event="reserve", id=ident, model=m, slot=pos)
        assert reply["event"] == "receipt" and reply["finish"] == "stop" and reply["breach"] is None
        assert all(reply[f] == slot[f] for f in ("id","slot","model","input_tokens","wrapped_sha256"))
        k = keys[ident]
        answer = reply["text"].strip(" \t\r\n")
        hit = int(answer == k["expected"])
        exact[arm,ident] = hit
        result = report["outcomes"][arm+"/"+ident]
        assert hit == (result["grade"] == "correct")
        if "family" not in k and k["kind"] == "direct":
            task = "allocation" if k["task"] == "allocation" else (
                k["state"] if k["state"] in ("missing","conflict") else "supplied")
            cell = task+"/"+k["wording"], arm+"/"+k["view"]
            core[cell,"n"] += 1
            core[cell,"ok"] += hit
        if k["kind"] in ("direct","verified"):
            assert result["action"] == (answer if answer in k["order"] else None)
            if k["task"] == "allocation" and answer in ("A","B"):
                ok = [answer in w["eligible"] for w in k["worlds"]]
                assert result["risk"] == ("none" if all(ok) else "possible" if any(ok) else "definite")
                assert [v["amount_1e4_GBP"] for v in result["worlds"]] == [w["net"][answer] for w in k["worlds"]]
        if pos % 2064 == 0:
            assert next(journal) == dict(event="close_block", model=m, slots=2064)
    assert next(journal) == dict(event="close",slots=8256) and next(journal,None) is None
    assert len(exact) == len(report["outcomes"]) == 8256
    for name, section in report["original"]["sections"].items():
        for label, item in section["cells"].items():
            n = core[(name,label),"n"]
            assert item["scheduled"] == n and abs(item["mean_pp"] - 100*core[(name,label),"ok"]/n) < 1e-6
    for pair in report["pairs"]["supplement"] + report["pairs"]["original_pairs"]:
        left,right = [keys[pair[p]] for p in ("left","right")]
        assert (left["state"],right["state"]) == tuple(pair["pair"].split("/"))
        assert all(left[f] == right[f] for f in ("task","site","view","wording","order","block"))
        assert pair["both"] == exact[pair["arm"],left["id"]] * exact[pair["arm"],right["id"]]
    for move in report["transitions"]:
        x, y = move["left"], move["right"]
        assert move["delta"] == exact[move["after"],y] - exact[move["before"],x]
        assert all(keys[x].get(f) == keys[y].get(f) for f in ("site","state","task","kind","mirror","option_flip"))
        axis = "wording" if move["axis"] == "wording" else "view"
        assert keys[x][axis] != keys[y][axis]
    for row in report["orders"]:
        arm = row["arm"]
        assert row["cells"]["00"] == row["anchor"]
        for code, ident in row["cells"].items():
            k = keys[ident]
            assert code == str(int(k.get("mirror",False))) + str(int(k.get("option_flip",False)))
            if code != "00":
                assert k["core_anchor"] == row["anchor"]
        a,b,c,d = [exact[arm,row["cells"][p]] for p in ("00","01","10","11")]
        assert row["all_four"] == bool(a*b*c*d) and row["interaction"] == d-c-b+a
    seen = []
    for probe in report["components"]:
        for kind, ident in probe["ids"].items():
            k = keys[ident]
            assert k["kind"] == kind and ("family" in k) == (probe["source"] == "supplement")
            assert (k["site"],k["view"],k["state"]) == (probe["unit"],probe["view"],probe["state"])
            seen.append((probe["arm"],ident))
    assert len(seen) == len(set(seen)) == 2112
    assert len(report["orders"]) == 576 and len(report["transitions"]) == 7776
    assert len(report["pairs"]["supplement"]) == len(report["pairs"]["original_pairs"]) == 1344
    return dict(exact_outcomes=len(exact), order_factorials=576, component_slots=len(seen), transitions=7776)


def audit(target, original, supplement):
    if not __debug__:
        raise ValueError("assertions required")
    # Only public strings enter the solver. No benchmark or generator modules are imported.
    messages = rows(target/PUBLIC)
    assert len(messages) == len({p["prompt"] for p in messages}) == 2064
    guesses = {p["id"]: predict(p["prompt"]) for p in messages if set(p) == {"id","prompt"}}
    assert len(guesses) == 2064
    first = parent(original,"phase4c1",target)
    second = parent(supplement,"phase4c1a",target)
    assert (len(first),len(second)) == (816,1248)
    streams = iter(first), iter(second)
    ranks = sorted(range(2064), key=lambda n: sha(f"43112/{n}".encode()))
    ordered = [next(streams[int(n>=816)]) for n in ranks]
    keys = rows(target/PRIVATE)
    for (p,k,*_), public, key in zip(ordered,messages,keys,strict=True):
        assert (p,k) == (public,key) and public["id"] == key["id"]
        compare(guesses.pop(public["id"]),key)
    slots = rows(target/"plan/slots.jsonl")
    tokens = Counter()
    assert len(slots) == 8256 and not guesses
    for j, slot in enumerate(slots):
        p,_,source,line,expected = ordered[j%2064]
        m = MODELS[j//2064]
        assert (slot["slot"],slot["model"],slot["id"],slot["parent"],slot["row"]) == (j+1,m,p["id"],source,line)
        assert slot["prompt_sha256"] == sha(p["prompt"].encode())
        if m == "gemma":
            turn = f"<bos><start_of_turn>user\n{p['prompt']}<end_of_turn>\n<start_of_turn>model\n"
        else:
            turn = f"<|im_start|>user\n{p['prompt']}<|im_end|>\n<|im_start|>assistant\n"
            if m != "4b":
                turn += "<think>\n\n</think>\n\n"
        assert slot["wrapped_sha256"] == sha(turn.encode())
        assert [slot[f] for f in ("input_tokens","first_record","directive")] == expected[m]
        assert slot["input_tokens"] + 96 <= 2048
        tokens[m] += slot["input_tokens"]
    assert tokens.total() == 6721256
    checks = check_scores(target, {k["id"]: k for k in keys}, slots)
    files = {f.relative_to(target).as_posix(): sha(f.read_bytes()) for f in target.rglob("*")
             if f.is_file() and f.name not in ("decision.json","manifest.json")}
    return dict(source="synthetic projection and MOCK journal", files=files, slots=len(slots), tokens=tokens,
                keys=len(keys), original=len(first), supplement=len(second), scoring=checks, model_calls=0,
                human_responses=0)


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])), indent=2, sort_keys=True))
