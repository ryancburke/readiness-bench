"""Paired falsification and the predeclared structural decision, separately by generator."""

from collections import Counter, defaultdict
from itertools import product
import json

from ..artifacts import json_bytes
from ..experiment.pilot import sha
from ..phase4a.domain import ABSTAIN
from ..phase4a1.diagnostics import require
from ..phase4a1.reference import solve
from ..phase4a1b import guards as old, panel as previous
from ..phase4a1b.config import PROOF as PRIOR_PROOF
from ..scoring import classify
from .cases import CONTEXTS
from .config import BLOCKS, PLAN, STOP, VERSION, VIEWS, block_for, decode
from .panel import KINDS, SQUARE, load
from .procedures import METHODS, predict

TARGETS = {context+"_"+name: "alternate" for context in CONTEXTS for name, _, _ in SQUARE}
TARGETS.update({scope+"_"+name: "inactive" for scope in ("local", "alone")
                for name in ("active", "active_after_expired")})
TARGETS.update(local_compensated="inactive", sole_expiry="open_ended", conflict_expiry="open_ended")
INERT_LOCAL = ("local_expired", "local_expired_after_active", "alone_expired", "alone_expired_after_active")
CORE = ("group_middle", "group_final", "local_active", "sole_expiry", "conflict_expiry")


def clear(*keys):
    for k in keys:
        for w in k["worlds"]:
            a, b = w["a_kwh"]*w["b_kg"], w["b_kwh"]*w["a_kg"]
            if not min(a, b) or 100*abs(a-b) < PLAN["wide_min_pct"]*max(a, b):
                return False
    return True


def predecessor(root, prior):
    """Match every earlier key and pair under the new text IDs, then replay all omissions."""
    panel, links = previous.load(prior)
    keys, crosswalk = {}, {}
    exact = {method: Counter() for method in METHODS}
    for prompt, k in panel:
        text = prompt["prompt"]
        current = sha(json_bytes([VERSION, text]))[:32]
        crosswalk[k["id"]] = current
        keys[current] = dict(k, id=current)
        for method, guess in predict(decode(text)).items():
            require(guess == k["expected"], "missed prior shortcut")
            exact[method][k["task"]] += 1
    n, m = len(keys), len(links)
    require((n, m) == (STOP["previous_prompts"], STOP["previous_links"]), "wrong predecessor")
    pairs = Counter(json_bytes(dict(l, first=crosswalk[l["first"]], second=crosswalk[l["second"]])) for l in links)
    del panel, links
    current_panel, current_links = load(root)
    for prompt, k in current_panel:
        i = prompt["id"]
        if i in keys:
            require(k == keys.pop(i) and i == sha(json_bytes([VERSION, prompt["prompt"]]))[:32],
                    "inherited target or text drift")
    require(not keys and not (pairs-Counter(map(json_bytes, current_links))), "lost inherited case or link")
    return dict(inherited_texts_and_keys=n, inherited_links=m, exact_by_task=exact,
                all_jointly_correct_per_method=m, model_calls=0)


def legacy(panel, links):
    """Compare every old fault stratum on the revised panel. Only panel sizes differ."""
    result = old.audit(panel, links)
    sizes = Counter(block_for(k["site"]) for _, k in panel)
    evidence = (PRIOR_PROOF/"guards.json").read_bytes()
    expected = json.loads(evidence)
    require(sum(v["prompts_checked"] for v in expected["blocks"].values()) == STOP["previous_prompts"],
            "unexpected prior size")
    for block, counts in result["blocks"].items():
        require(counts["prompts_checked"] == sizes[block] and len(counts["faults_exposed"]) ==
                STOP["previous_faults"], "legacy coverage")
        expected["blocks"][block]["prompts_checked"] = sizes[block]
    require(json_bytes(result) == json_bytes(expected), "legacy fault outcomes changed")
    return dict(prior_guard_digest=sha(evidence), previous_faults=STOP["previous_faults"],
                revised_prompts_checked=sizes)


def enforce(stats):
    for name in CORE:
        row = stats[name]
        require(row["changed_sites"] >= STOP["minimum_changed_per_block"]
                and row["stable_sites"] >= STOP["minimum_stable_per_block"]
                and row["clear_changed_sites"] >= STOP["minimum_clear_per_block"], f"weak contrast {name}")
    for name, method in TARGETS.items():
        row = stats[name]
        require(row["changed"] and row["stable"], f"missing contrast {name}")
        for tested in (method, "combined"):
            c = row[tested]
            require(c["joint_changed"] <= STOP["maximum_blind_joint_hits"] and c["same"] == row["pairs"],
                    f"{tested} saw {name} or escaped")
            if name in ("sole_expiry", "conflict_expiry"):
                error = "unsupported_choice" if name == "sole_expiry" else "unnecessary_abstention"
                require(c[error] == row["changed"], "lost expiry witness")
    for name in INERT_LOCAL:
        row = stats[name]
        require(not row["changed"] and all(row[m]["wrong_choice"] > 0 for m in ("inactive", "combined")),
                "lost irrelevant local label witness")
    for group in ("missing", "conflict"):
        for direction in ("to_deferral", "from_deferral"):
            require(sum(stats[group+"_"+x][direction] for x in ("middle", "final")) > 0,
                    "missing change in decision support")
    for name, field in (("other_dup_date", "clear_choices"), ("other_opp_date", "clear_deferrals")):
        require(stats[name][field] >= STOP["minimum_clear_per_block"] and not stats[name]["changed"],
                "missing clear distractor example")


def audit(panel, links):
    lookup, guesses = {}, {}
    totals, failures = defaultdict(Counter), defaultdict(Counter)
    for prompt, k in panel:
        case = decode(prompt["prompt"])
        require(solve(case) == k["expected"], "reference mismatch")
        attempts = predict(case)
        block = block_for(k["site"])
        totals[block][k["task"]] += 1
        for method, answer in attempts.items():
            failures[block, method][k["task"]] += answer != k["expected"]
        if k["task"] == "action":
            lookup[k["id"]] = k
            guesses[k["id"]] = attempts
    counts = defaultdict(Counter)
    sites = defaultdict(set)
    diagnostics = defaultdict(Counter)
    for link in links:
        name = link["kind"]
        if link["task"] != "action" or name not in KINDS:
            continue
        i, j, s = link["first"], link["second"], link["site"]
        a, b = lookup[i], lookup[j]
        change = a["expected"] != b["expected"]
        require(change == link["changes"] and a["site"] == b["site"] == s, "crossed factory")
        idx = block_for(s), name, link["view"], link["guidance"]
        c = counts[idx]
        c["pairs"] += 1
        sensitivity = "changed" if change else "stable"
        c[sensitivity] += 1
        sites[idx, sensitivity+"_sites"].add(s)
        c["to_deferral"] += change and b["expected"] == ABSTAIN
        c["from_deferral"] += change and a["expected"] == ABSTAIN
        if clear(a, b):
            group = "clear_deferrals" if a["expected"] == ABSTAIN else "clear_choices"
            sites[idx, "clear_changed_sites" if change else group].add(s)
        method = TARGETS.get(name, "inactive" if name in INERT_LOCAL else None)
        if method:
            for tested in (method, "combined"):
                row = diagnostics[idx, tested]
                x, y = guesses[i][tested], guesses[j][tested]
                row["same"] += x == y
                row["joint_"+sensitivity] += (x, y) == (a["expected"], b["expected"])
                for key, guess in ((a, x), (b, y)):
                    row[classify(key["expected"], {"response": guess})] += 1

    report = {}
    for block in BLOCKS:
        comparisons = {}
        for name, view, guide in product(KINDS, VIEWS, PLAN["guidance"]):
            idx = block, name, view, guide
            row = counts[idx]
            require(row["pairs"] > 0, "missing stratum")
            for field in ("changed_sites", "stable_sites", "clear_changed_sites", "clear_choices", "clear_deferrals"):
                row[field] = len(sites[idx, field])
            for method in METHODS:
                if (idx, method) in diagnostics:
                    row[method] = diagnostics[idx, method]
            require(comparisons.setdefault(name, row) == row, "disagreement between views or guides")
        enforce(comparisons)
        report[block] = dict(pairs_per_view_and_guidance=comparisons, scheduled=totals[block],
                             errors_by_method={m: failures[block, m] for m in METHODS})
    return dict(checked_views=VIEWS, guidance=PLAN["guidance"], blocks=report,
                scope="deterministic falsification only", models_invoked=0)
