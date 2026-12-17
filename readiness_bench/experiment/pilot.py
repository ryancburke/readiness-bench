"""Build the frozen pilot, reconcile counterfactuals, and keep schedules separate."""

import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..reference import ABSTAIN, POLICIES, Run, Site, stratum, verified_reference
from .evidence import read
from .leakage import PROBES, associations, support
from .prompts import CONDITIONS, FACTORIAL, Condition, render
from .sampling import DESIGN, Case, cue_audit, generate, relative_gap, shortcut

PIN = Path(__file__).with_name("phase2c-v1.sha256")
LEVELS = set(DESIGN["levels"].values())
PANELS = {
    "minimal": {name for name, c in FACTORIAL.items() if c.supplied},
    "factorial": set(FACTORIAL),
    "ladder": LEVELS,
    "expanded": set(FACTORIAL) | LEVELS,
    "controls": set(CONDITIONS) - set(FACTORIAL) - LEVELS,
    "full": set(CONDITIONS),
}
FLIP = {"A": "B", "B": "A", ABSTAIN: ABSTAIN}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def visible(case: Case, c: Condition) -> str:
    rows = case.site.runs
    rule = case.site.policy if c.supplied else None
    if c.change == "reverse":
        rows = rows[::-1]
    elif c.change == "swap-lines":
        rows = tuple(r._replace(line=FLIP[r.line]) for r in rows)
    elif c.change == "other-rule":
        rule = "exclude" if rule == "all" else "all"
    return render(rows, c, case.output, case.normal, rule)


def reconcile(case: Case, c: Condition, audit: dict) -> str:
    """Check all admissible worlds against the source, including counterfactual mappings."""
    rule = case.site.policy
    if c.change == "other-rule":
        rule = next(p for p in POLICIES if p != rule)
    rules = [rule] if c.supplied else list(POLICIES)
    claims = rules if c.supplied or c.change == "conflict" else []
    if c.change == "repeat-rule":
        claims = claims * 2
    coded = c.layout == "coded"
    output = case.output if coded else "output (kg)"
    normal = case.normal if coded else "normal"
    outputs = [output] if c.numbers else ["X17", "X42"]
    normals = [normal] if c.status else ["P", "Q"]
    worlds = {(w["output"], w["normal"], w["rule"]): w for w in audit["worlds"]}
    if (set(worlds) != set(product(outputs, normals, rules)) or len(worlds) != len(audit["worlds"])
            or audit["task"] != c.task or audit["steps"] != c.guided
            or audit["policy_claims"] != claims or audit["irrelevant_memo"] != (c.change == "memo")
            or audit["energy_units_per_kwh"] != (1000 if c.change == "wh" else 1)):
        raise ValueError("evidence inventory mismatch")
    winners = set()
    for (x, n, p), world in worlds.items():
        rows = []
        for r in case.site.runs:
            line = FLIP[r.line] if c.change == "swap-lines" else r.line
            status = r.kind if n == normal else {"C": "N", "N": "C"}[r.kind]
            kg, kwh = (r.kg, r.kwh) if x == output else (r.kwh, r.kg)
            rows.append(Run(line, status, kg, kwh))
        if c.change == "reverse":
            rows.reverse()
        ref = verified_reference(Site(tuple(rows), p))[p]
        if (world["rows"] != rows or world["totals"] != list(ref[:4]) or world["winner"] != ref.winner):
            raise ValueError("source and visible world disagree")
        winners.add(ref.winner)
    expected = {"decision": winners, "field": set(outputs), "status": set(normals)}[c.task]
    action = next(iter(expected)) if len(expected) == 1 else ABSTAIN
    if action != audit["identified"][c.task]:
        raise ValueError("identifiability mismatch")
    return action


def build() -> dict[str, bytes]:
    cases = generate()
    prompts, schedule, answers, inventory, sources = [], [], [], [], []
    labels = defaultdict(Counter)
    lengths = defaultdict(list)
    cues = Counter()
    leakage = defaultdict(Counter)
    witnesses = 0
    for case in cases:
        site = case.site
        truth = verified_reference(site)
        group = stratum(truth)
        winner = truth[site.policy].winner
        naive = {name: shortcut(site, name) for name in DESIGN["targets"]}
        for name, value in naive.items():
            cues[f"{name}/{value == winner}"] += 1
        cues["first_line_correct"] += site.runs[0].line == winner
        cues["last_line_correct"] += site.runs[-1].line == winner
        sources.append({**asdict(case), "site": {"policy": site.policy,
                        "runs": [r._asdict() for r in site.runs]}, "winner": winner, "stratum": group,
                        "relative_gap": str(relative_gap(site)), "shortcuts": naive})
        for name, c in CONDITIONS.items():
            prompt = visible(case, c)
            audit = read(prompt)
            action = reconcile(case, c, audit)
            labels[name][action] += 1
            lengths[name].append(len(prompt))
            witnesses += len(audit["worlds"])
            rid = sha((DESIGN["version"] + "\n" + prompt).encode())[:32]
            prompts.append({"id": rid, "prompt": prompt})
            schedule.append({"id": rid, "condition": name, "contract": c.task + "-v1",
                             "prompt_sha256": sha(prompt.encode())})
            answers.append({"id": rid, "site": case.number, "stratum": group, "condition": name,
                            "task": c.task, "expected": action})
            if name in PROBES:
                options = support(audit, PROBES[name])
                audit["private_selection_sensitivity"] = options
                for prior, values in options.items():
                    leakage[name][prior] += len(values) == 1
            inventory.append({"id": rid, **audit})
    if len(set(p["id"] for p in prompts)) != len(prompts):
        raise ValueError("duplicate prompt")
    Random(f"{DESIGN['seed']}/schedule").shuffle(schedule)
    indexed = {p["id"]: p for p in prompts}
    files = {
        "prompts.jsonl": jsonl(indexed[t["id"]] for t in schedule),
        "schedule.jsonl": jsonl(schedule),
        "private/sites.jsonl": jsonl(sources),
        "private/answers.jsonl": jsonl(answers),
        "private/inventory.jsonl": jsonl(inventory),
        "private/audit.json": json_bytes({
            "synthetic_only": True, "labels": labels, "decision_cues": cues,
            "uniquely_identified": leakage, "associations": associations(cases),
            "mapping_cues": cue_audit([c.site for c in cases]),
            "characters": {k: [min(v), max(v), sum(v)] for k, v in lengths.items()},
        }, pretty=True),
    }
    manifest = {
        "design": DESIGN, "sites": len(cases), "worlds": witnesses,
        "conditions": {name: asdict(c) for name, c in CONDITIONS.items()},
        "panels": {k: sorted(v) for k, v in PANELS.items()},
        "counts": {k: len(v) * len(cases) for k, v in PANELS.items()},
        "sha256": {name: sha(data) for name, data in files.items()},
    }
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    return files


def _check_pin(data: bytes) -> None:
    if sha(data) != PIN.read_text(encoding="ascii").strip():
        raise ValueError("unrecognised Phase 2C manifest")


def create(root: Path) -> None:
    files = build()
    _check_pin(files["manifest.json"])
    root.mkdir(parents=True, exist_ok=False)
    (root / "private").mkdir(mode=0o700)
    for name, data in files.items():
        write_new(root / name, data)


def verify(root: Path) -> dict:
    files = build()
    _check_pin(files["manifest.json"])
    for name, data in files.items():
        if (root / name).read_bytes() != data:
            raise ValueError(f"regeneration mismatch for {name}")
    return json.loads(files["manifest.json"])


def public_schedule(root: Path, panel: str) -> list[dict]:
    """Only these three pinned files are needed on the execution side."""
    manifest = (root / "manifest.json").read_bytes()
    _check_pin(manifest)
    info = json.loads(manifest)
    if (json_bytes(info["design"]) != json_bytes(DESIGN)
            or info["conditions"] != {k: asdict(c) for k, c in CONDITIONS.items()}
            or info["panels"] != {k: sorted(v) for k, v in PANELS.items()}):
        raise ValueError("experiment design drift")
    records = []
    for name in ("schedule.jsonl", "prompts.jsonl"):
        data = (root / name).read_bytes()
        if sha(data) != info["sha256"][name]:
            raise ValueError(f"unverified {name}")
        records.append([json.loads(line) for line in data.splitlines()])
    return [{**s, "prompt": p["prompt"]} for s, p in zip(*records, strict=True)
            if s["condition"] in info["panels"][panel]]
