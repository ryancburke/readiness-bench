"""Build from Phase 3D sources. Only opaque calls and visible text leave the evaluator."""

import json
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.sites import FLIP, sql_totals
from ..comparison.views import directive
from ..experiment.pilot import sha
from ..phase3d.design import EXTRA, SITES, VARIANTS, sites
from ..phase3d.panel import QUESTION, block
from ..reference import ALL, EXCLUDE
from .design import BUDGET, CELLS, CONTROL, DUAL, KNOWN, SEED, STEPS, VERSION, aliases, column_layout

ROOT = Path(__file__).parent
PUBLIC = "prompts.jsonl"
RULE_KEY = {"ALL": ALL, "NORMAL": EXCLUDE}
POLICIES = "ALL counts every run. NORMAL excludes changeovers. The same rule applies to both lines."
UNCERTAIN = "If the evidence does not establish a unique winner, choose INSUFFICIENT."


def pin():
    return json.loads((ROOT / "pins.json").read_bytes())


def routing(rates, assignment, first, order, rule):
    lines = ["Which column does the local rule select for official energy intensity?",
             POLICIES, "If no unique column is specified, choose INSUFFICIENT.",
             "column rule line_1_kWh_per_kg line_2_kWh_per_kg"]
    for column in (first, FLIP[first]):
        [policy] = [r for r in KNOWN if assignment[r] == column]
        lines.append(" ".join([column, policy, *(rates[RULE_KEY[policy], l] for l in "AB")]))
    return "\n".join([*lines, f"Local rule: {rule}.", directive(order)])


def decision(task, rule, order, first, columns, table, rates):
    lines = [QUESTION, POLICIES, UNCERTAIN]
    if task in DUAL:
        lines += ["Candidate rates in kWh/kg.", STEPS if task == "guided" else CONTROL,
                  "line " + " ".join(columns)]
    else:
        lines += ["Only eligible runs are included for the local rule.",
                  "line kg kWh" if task == "totals" else "line kWh_per_kg"]
    for line in (first, FLIP[first]):
        if task == "totals":
            values = list(map(str, table[RULE_KEY[rule], line]))
        else:
            values = [rates[RULE_KEY[r], line] for r in (columns if task in DUAL else [rule])]
        lines.append(" ".join([line, *values]))
    return "\n".join([*lines, f"Local rule: {rule}.", directive(order)])


def build() -> dict[str, bytes]:
    factories, pairs = sites(), []
    labels = aliases(factories)
    for site in factories:
        (_, _, _, original), _ = block(site, "base")
        for v in VARIANTS if site.slot in EXTRA else ("base",):
            (data, order, _, rates), answers = block(site, v)
            table = sql_totals(data)
            first_line = data.assignments[0][2]
            cols = KNOWN if site.all_first else KNOWN[::-1]
            mapping, first_col = column_layout(labels[site.slot], v)
            for task, rule in CELLS:
                if task == "route":
                    prompt = routing(original, mapping, first_col, order, rule)
                    expected, first = mapping[rule], first_col
                else:
                    prompt = decision(task, rule, order, first_line, cols, table, rates)
                    expected, first = answers[rule], first_line
                digest = sha(prompt.encode())
                ident = sha(json_bytes([VERSION, digest]))[:32]
                visible = dict(call=ident, prompt=prompt, prompt_sha256=digest, cap=32)
                key = dict(call=ident, site=site.slot, variant=v, task=task, rule=rule,
                           stratum=site.stratum, order=order, first=first, expected=expected)
                pairs.append((visible, key))
    Random(f"{SEED}/order").shuffle(pairs)
    prompts, keys = zip(*pairs, strict=True)
    if len(prompts) != BUDGET or len({p["call"] for p in prompts}) != BUDGET:
        raise ValueError("duplicate or incomplete schedule")
    return {PUBLIC: jsonl(prompts), "private/key.jsonl": jsonl(keys)}


def verify_panel(root: Path, *, create=False) -> dict:
    files = build()
    hashes = {k: sha(v) for k, v in files.items()}
    if hashes != pin()["panel"]:
        raise ValueError("panel or key differs from the frozen design")
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root / "private").mkdir(mode=0o700)
        for k, content in files.items():
            write_new(root / k, content)
    if any((root / k).read_bytes() != content for k, content in files.items()):
        raise ValueError("unexpected public panel or private key")
    return dict(version=VERSION, sites=len(SITES), base=len(CELLS)*len(SITES),
                per_model=BUDGET, fingerprints=hashes)


def public(root: Path) -> list:
    data = (root / PUBLIC).read_bytes()
    if sha(data) != pin()["panel"][PUBLIC]:
        raise ValueError("different public schedule")
    return list(map(json.loads, data.splitlines()))
