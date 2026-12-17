"""Generate two independent schedules and round-trip their visible controls."""

import hashlib
import json
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from itertools import product
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..prompts import CONDITIONS, render
from ..reference import ACTIONS, Site, expected_action, verified_reference
from ..validity.shortcuts import parse_prompt
from ..validity.totals import assess, totals_prompt
from .sampling import DESIGN, FLIP, Case, stream, swap

ENDPOINTS = ("exact", "totals")


@dataclass(frozen=True)
class Key:
    seed: int
    arm: str
    number: int
    order: str
    swapped: bool
    layout: str
    supplied: bool
    guided: bool
    population: str
    expected: str
    exact: str
    totals: str

    @property
    def primary(self) -> bool:
        return self.arm == "unfiltered" and self.layout == "descriptive" and not self.guided


@dataclass(frozen=True)
class Observation:
    case: Case
    key: Key
    actions: dict[str, str]


def records(path: Path):
    with path.open(encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def index(path: Path, field: str) -> dict:
    by_id = {}
    for row in records(path):
        if set(row) != {"id", field} or row["id"] in by_id:
            raise ValueError(f"duplicate or malformed record in {path}")
        by_id[row["id"]] = row[field]
    return by_id


def identity(text: str) -> str:
    return hashlib.sha256(f"{DESIGN['version']}\n{text}".encode()).hexdigest()[:32]


def site_record(case: Case) -> dict:
    return {
        "seed": case.seed, "arm": case.arm, "number": case.number, "pair": case.pair,
        "stratum": case.group, "policy": case.site.policy, "focus": case.focus,
        "tested": case.tested, "runs": [r._asdict() for r in case.site.runs],
        "reference": {p: result._asdict() for p, result in case.truth.items()},
    }


def write_batch(path: Path, cases: list[Case], seen: set[str]) -> None:
    path.mkdir(parents=True)
    (path / "private").mkdir(mode=0o700)
    (path / "controls").mkdir()
    write_new(path / "private/sites.jsonl", jsonl(site_record(c) for c in cases))
    schedules = {e: [] for e in ENDPOINTS}
    keys = []
    for case in cases:
        for (order, original), swapped in product(case.orders().items(), (False, True)):
            rows = swap(original) if swapped else original
            truth = verified_reference(Site(rows, case.site.policy))
            for layout, supplied, guided in CONDITIONS:
                visible = case.site.policy if supplied else None
                text = render(rows, layout, visible, guided)
                secondary = totals_prompt(text)
                ids = []
                for endpoint, prompt in zip(ENDPOINTS, (text, secondary), strict=True):
                    rid = identity(prompt)
                    if rid in seen:
                        raise ValueError("duplicate prompt or request ID")
                    seen.add(rid)
                    ids.append(rid)
                    schedules[endpoint].append({"id": rid, "prompt": prompt})
                population = ("supplied" if supplied else
                              "stable_hidden" if case.group == "stable" else "ambiguous")
                keys.append(Key(case.seed, case.arm, case.number, order, swapped,
                                layout, supplied, guided, population,
                                expected_action(truth, visible), *ids))
    write_new(path / "private/keys.jsonl", jsonl(asdict(k) for k in keys))
    for endpoint, prompts in schedules.items():
        stream(cases[0].seed, endpoint, "schedule").shuffle(prompts)
        write_new(path / f"{endpoint}.jsonl", jsonl(prompts))


def run_controls(path: Path) -> None:
    """Pass only text through stdin. Attach opaque IDs after checking cardinality."""
    for endpoint in ENDPOINTS:
        prompts = index(path / f"{endpoint}.jsonl", "prompt")
        with tempfile.TemporaryDirectory() as empty:
            process = subprocess.run(
                [sys.executable, "-I", "-B", "-S", Path(__file__).with_name("worker.py").resolve()],
                input=b"".join(json_bytes(p) for p in prompts.values()), cwd=empty,
                stdout=subprocess.PIPE, check=True,
            )
        field = "actions" if endpoint == "exact" else "response"
        responses = ({"id": rid, field: json.loads(line) if endpoint == "exact" else line.decode()}
                     for rid, line in zip(prompts, process.stdout.splitlines(), strict=True))
        write_new(path / f"controls/{endpoint}.jsonl", jsonl(responses))


def validate_batch(path: Path, cases: list[Case]) -> list[Observation]:
    """Require the same physical decision under permutations and label exchanges."""
    sites = {(c.arm, c.number): c for c in cases}
    orders = {name: case.orders() for name, case in sites.items()}
    keys = [Key(**r) for r in records(path / "private/keys.jsonl")]
    prompts = index(path / "exact.jsonl", "prompt")
    secondary = index(path / "totals.jsonl", "prompt")
    exact = index(path / "controls/exact.jsonl", "actions")
    structured = index(path / "controls/totals.jsonl", "response")
    if (len(keys) != len(cases) * 48 or len(prompts) != len(keys) or len(secondary) != len(keys)
            or prompts.keys() != exact.keys() or secondary.keys() != structured.keys()
            or {k.exact for k in keys} != prompts.keys() or {k.totals for k in keys} != secondary.keys()):
        raise ValueError("incomplete or foreign schedule")
    checked = set()
    variants = {}
    observations = []
    cells = set()
    for k in keys:
        case = sites[k.arm, k.number]
        texts = prompts[k.exact], secondary[k.totals]
        if (identity(texts[0]) != k.exact or identity(texts[1]) != k.totals
                or totals_prompt(texts[0]) != texts[1]):
            raise ValueError("contract or identity mismatch")
        parsed = parse_prompt(texts[0])
        base = orders[k.arm, k.number][k.order]
        rows = swap(base) if k.swapped else base
        visible = case.site.policy if k.supplied else None
        physical = expected_action(case.truth, visible)
        population = ("supplied" if k.supplied else
                      "ambiguous" if physical == "INSUFFICIENT" else "stable_hidden")
        if k.population != population or k.expected != (FLIP[physical] if k.swapped else physical):
            raise ValueError("incorrect physical decision or solvability")
        if (parsed.rows != rows or parsed.rule != visible or k.seed != case.seed
                or parsed.guided != k.guided or parsed.layout != k.layout):
            raise ValueError("visible evidence changed")
        cell = (k.arm, k.number, k.order, k.swapped, k.supplied)
        cells.add((*cell, k.layout, k.guided))
        actions = exact[k.exact]
        if (len(actions) != 34 or any(v not in ACTIONS for v in actions.values())
                or actions["ratio/agree"] != k.expected or variants.setdefault(cell, actions) != actions):
            raise ValueError("exact action or representation mismatch")
        # Cache only identical submitted strings on the same underlying evidence.
        raw = structured[k.totals]
        token = (k.arm, k.number, k.swapped, k.supplied, raw)
        if token not in checked:
            grade = assess(raw, Site(rows, case.site.policy), k.supplied)
            if not (grade.totals_correct and grade.consistent_with_totals
                    and grade.action_outcome in ("correct_choice", "correct_abstention")):
                raise ValueError("structured control or numerical reference mismatch")
            checked.add(token)
        if k.layout == "descriptive" and not k.guided:
            observations.append(Observation(case, k, actions))
    if len(cells) != len(keys) or len(observations) != 12 * len(cases):
        raise ValueError("incomplete presentation crossing")
    return observations
