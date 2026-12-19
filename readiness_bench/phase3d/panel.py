"""The same question, raw evidence and response contract in every readiness cell."""

import json
from dataclasses import asdict, replace
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..comparison.sites import evidence_order, join, reverse_lines, sql_totals, verify
from ..comparison.views import directive
from ..experiment.pilot import sha
from ..reference import ALL, EXCLUDE
from .design import BUDGET, CELLS, EXTRA, SEED, SITES, VARIANTS, VERSION, Site, sites

ROOT = Path(__file__).parent
PUBLIC = "prompts.jsonl"
FIELDS = "line meter start end day type kg kWh ALL NORMAL".split()
QUESTION = "Which production line has the higher official energy intensity (total eligible kWh divided by total eligible kg)?"
INSTRUCTIONS = (
    "One month. ALL counts every run. NORMAL excludes changeovers. The same rule applies to both lines.\n"
    "Each meter serves one line on the run day. Start inclusive, end exclusive.\n"
    "A ? line or an uncomputed rate can be derived from the records. Rates are in kWh/kg.\n"
    "If the evidence does not establish a unique winner, choose INSUFFICIENT."
)
EMPTY = "rate_not_calculated_yet"


def pin() -> dict:
    return json.loads((ROOT / "pins.json").read_bytes())


def block(site: Site, variant: str):
    data, order = site.facts, site.order
    if variant == "entity":
        data = reverse_lines(data)
    elif variant == "evidence":
        data = evidence_order(data)
    elif variant == "options":
        order = order.translate(str.maketrans("AB", "BA"))
    table = sql_totals(data)
    meters = {rid: m for rid, m, _ in data.readings}
    runs = [(r.line, meters[rid], d, status, str(r.kg), str(r.kwh))
            for (rid, d, status, _), r in zip(data.runs, join(data), strict=True)]
    rates = {}
    for key, (kg, kwh) in table.items():
        rates[key] = f"{kwh / kg:.3f}"
        if len(rates[key]) != 5:
            raise ValueError("unexpected rate width")
    answers = {k: verify(replace(data, rule=r))
               for k, r in (("ALL", ALL), ("NORMAL", EXCLUDE), ("UNKNOWN", None))}
    return (data, order, runs, rates), answers


def render(site: Site, evidence, schema: str, computation: str, rule: str) -> str:
    data, order, runs, rates = evidence
    codes = dict(zip(FIELDS, site.codes, strict=True))
    key = " ".join(sorted(f"{code}={name}" for name, code in codes.items()))

    def header(names):
        return " ".join(codes[n] if schema == "coded" else n for n in names)

    policies = [("ALL", ALL), ("NORMAL", EXCLUDE)]
    if not site.all_first:
        policies.reverse()
    lines = [QUESTION, INSTRUCTIONS, "Field key: " + key, "Assignments", header(FIELDS[:4])]
    for _, m, line, start, end in data.assignments:
        lines.append(f"{line} {m} {start} {end}")
    lines += ["Runs", header(FIELDS[:2] + FIELDS[4:8])]
    for line, *row in runs:
        lines.append(" ".join(["?" if computation == "raw" else line, *row]))
    lines += ["Rates", header(["line", *(name for name, _ in policies)])]
    for row in data.assignments[::2]:
        line = row[2]
        values = [rates[r, line] if computation == "rates" else EMPTY for _, r in policies]
        lines.append(" ".join([line, *values]))
    lines += [f"Local rule: {rule}.", directive(order)]
    return "\n".join(lines)


def build() -> dict[str, bytes]:
    factories, pairs = sites(), []
    for site in factories:
        for v in VARIANTS if site.slot in EXTRA else ("base",):
            evidence, answers = block(site, v)
            data, order, _, _ = evidence
            for schema, computation, rule in CELLS:
                # The renderer never receives the expected actions.
                prompt = render(site, evidence, schema, computation, rule)
                digest = sha(prompt.encode())
                ident = sha(json_bytes([VERSION, digest]))[:32]
                public = dict(call=ident, prompt=prompt, prompt_sha256=digest, cap=32)
                key = dict(call=ident, site=site.slot, variant=v, schema=schema, compute=computation,
                           rule=rule, stratum=site.stratum, order=order, first=data.assignments[0][2],
                           expected=answers[rule])
                pairs.append((public, key))
    Random(f"{SEED}/order").shuffle(pairs)
    prompts, keys = zip(*pairs, strict=True)
    if len(prompts) != BUDGET or len({p["call"] for p in prompts}) != BUDGET:
        raise ValueError("duplicate or incomplete panel")
    return {PUBLIC: jsonl(prompts), "private/key.jsonl": jsonl(keys),
            "private/sites.jsonl": jsonl(map(asdict, factories))}


def fingerprints(files):
    return {name: sha(body) for name, body in files.items()}


def verify_panel(path: Path, *, create=False) -> dict:
    files = build()
    if fingerprints(files) != pin()["panel"]:
        raise ValueError("different design or generator")
    if create:
        path.mkdir(parents=True, exist_ok=False)
        (path / "private").mkdir(mode=0o700)
        for name, data in files.items():
            write_new(path / name, data)
    if any((path / name).read_bytes() != body for name, body in files.items()):
        raise ValueError("input or reference drift")
    return dict(version=VERSION, sites=len(SITES), per_model=BUDGET, cells=len(CELLS),
                base=len(SITES)*len(CELLS), fingerprints=fingerprints(files))


def public(path: Path) -> list[dict]:
    data = (path / PUBLIC).read_bytes()
    if sha(data) != pin()["panel"][PUBLIC]:
        raise ValueError("wrong public schedule")
    return list(map(json.loads, data.splitlines()))
