"""Generate and independently verify the exposed development panel. Never dispatch it."""

import json
from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path
from random import Random

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from .diagnostics import audit_design, surface_audit
from .domain import ABSTAIN, ALL, FLIP, NORMAL, RULES, Decision, World
from .evaluate import fractions, sql
from .generate import PLAN, ROOT, SEED, evidence, factories, present, project
from .reader import read
from .render import Display, graph, render
from .witnesses import verify_examples

PUBLIC = "prompts.jsonl"
PRIVATE = "private/key.jsonl"
VIEWS = tuple(PLAN["views"])
VERSION = PLAN["version"]


def styles(sites):
    """Balance each layout bit within each pair of physical winners."""
    result = {}
    for pair, wave in product(product("AB", repeat=2), range(2)):
        group = [s for s in sites if (s.slot-1)//48 == wave and tuple(w.choice for w in s.truth) == pair]
        flags = []
        for feature in ("energy", "status", "code"):
            values = [True, False]*6
            suffix = "/second" if wave else ""
            Random(f"{SEED}/layout/{pair}/{feature}{suffix}").shuffle(values)
            flags.append(values)
        for site, bits in zip(group, zip(*flags), strict=True):
            result[site.slot] = Display(site.order, False, False, RULES, *bits)
    return result


def display(style, variant, steps, slot):
    aliases = ("BLUE", "RED") if slot in PLAN["red_means_normal"] else ("RED", "BLUE")
    return replace(style, steps=steps, lower=variant == "lower",
                   order=style.order[1:] + style.order[:1] if variant == "options" else style.order,
                   names=aliases if variant == "aliases" else RULES)


def reference(site, state: str, variant: str) -> Decision:
    """Compare to the latent physical-event totals, including every admissible world."""
    worlds = []
    for w in site.truth:
        if state in RULES and state != w.rule:
            continue
        if variant == "entity":
            w = World(w.rule, w.b_kg, w.b_kwh, w.a_kg, w.a_kwh, FLIP[w.choice])
        if variant == "lower":
            w = w._replace(choice=FLIP[w.choice])
        worlds.append(w)
    return Decision(tuple(worlds), worlds[0].choice if worlds[0].choice == worlds[-1].choice else ABSTAIN)


def check_visible(text, view, data, style, truth):
    parsed = read(text)
    if (parsed.facts != data or parsed.view != view or parsed.names != style.names or
            parsed.order != style.order or parsed.steps != style.steps or parsed.lower != style.lower):
        raise ValueError("presentation or inventory mismatch")
    if fractions(parsed.facts, parsed.lower) != truth or sql(parsed.facts, parsed.lower) != truth:
        raise ValueError("decision, policy or intermediate totals mismatch")
    return parsed.triples


def conditions(site):
    for state, guidance in product(PLAN["states"], PLAN["guidance"]):
        yield state, guidance, "base"
    if site.slot in PLAN["alternate_sites"]:
        for state, variant in product(PLAN["states"], PLAN["alternates"]):
            yield state, "goal", variant


def build() -> dict[str, bytes]:
    sites = factories()
    diagnostics = audit_design(sites)
    layout = styles(sites)
    pairs, inventory, sources = [], {}, []
    concealed = graph_pairs = conflicts = 0
    for site in sites:
        sources.append(dict(site=site.slot, truth=[w._asdict() for w in site.truth]))
        for state, guidance, variant in conditions(site):
            style = display(layout[site.slot], variant, guidance == "steps", site.slot)
            data = evidence(site, state, variant)
            truth = reference(site, state, variant)
            # A canonical, evaluator-only fact inventory, with aliases resolved.
            assertions = sorted(graph(data, Display("ABI")))
            inventory_id = sha(json_bytes(assertions))
            inventory[inventory_id] = assertions
            if state in ("UNKNOWN", "CONFLICT"):
                other = project(site, NORMAL, hidden=state == "UNKNOWN", conflict=state == "CONFLICT")
                alternate = present(other, variant)
            linked = {}
            for view in VIEWS:
                text = render(data, view, style)
                triples = check_visible(text, view, data, style, truth)
                if triples:
                    linked[view] = triples
                if state in ("UNKNOWN", "CONFLICT"):
                    if text != render(alternate, view, style):
                        raise ValueError("private assignment changed unresolved public evidence")
                    concealed += int(state == "UNKNOWN")
                    conflicts += int(state == "CONFLICT")
                digest = sha(text.encode())
                ident = sha(json_bytes([VERSION, digest]))[:32]
                visible = dict(id=ident, prompt=text)
                private = dict(id=ident, site=site.slot, view=view, state=state, variant=variant,
                               guidance=guidance, order=style.order, inventory=inventory_id,
                               stratum="stable" if site.stable else "reversal",
                               path="direct" if site.direct else "inherited", expected=truth.answer,
                               worlds=[w._asdict() for w in truth.worlds])
                pairs.append((visible, private))
            if linked["L5"] != linked["EDGE"] or linked["L5"] != tuple(graph(data, style)):
                raise ValueError("different graph assertions or order")
            graph_pairs += 1
    Random(f"{SEED}/order").shuffle(pairs)
    if len(pairs) != 8064 or len({p["id"] for p, _ in pairs}) != len(pairs):
        raise ValueError("duplicate or incomplete panel")
    prompts, keys = zip(*pairs, strict=True)
    main = [k for k in keys if k["variant"] == "base"]
    actions = Counter(k["expected"] for k in main)
    if actions != {"A": 2016, "B": 2016, ABSTAIN: 1344}:
        raise ValueError("unbalanced primary actions")
    summary = dict(version=VERSION, design=PLAN, base=len(main), controls=len(keys)-len(main),
                   verified_prompts=len(keys), models_invoked=0, graph_pairs=graph_pairs,
                   hidden_checks=concealed, conflict_checks=conflicts, actions=dict(actions),
                   evaluator_worlds=sum(len(k["worlds"]) for k in keys),
                   inventories=len(inventory), development=diagnostics, witnesses=verify_examples(),
                   surface=surface_audit(pairs))
    files = {PUBLIC: jsonl(prompts), PRIVATE: jsonl(keys), "private/source.jsonl": jsonl(sources),
             "private/inventory.jsonl": jsonl(dict(id=k, triples=v) for k, v in sorted(inventory.items()))}
    summary["sha256"] = {name: sha(body) for name, body in files.items()}
    files["manifest.json"] = json_bytes(summary, pretty=True)
    return files


def verify(root: Path, *, create=False) -> dict:
    files = build()
    if sha(files["manifest.json"]) != (ROOT / "manifest.sha256").read_text().strip():
        raise ValueError("development panel differs from frozen version")
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root / "private").mkdir(mode=0o700)
        for name, content in files.items():
            write_new(root / name, content)
    for name, content in files.items():
        path = root / name
        if path.is_symlink() or path.read_bytes() != content:
            raise ValueError(f"unverified {name}")
    return json.loads(files["manifest.json"])


def load_panel(root: Path):
    """Read authenticated files for reports. Full semantic reconstruction is 'verify'."""
    manifest = (root / "manifest.json").read_bytes()
    if sha(manifest) != (ROOT / "manifest.sha256").read_text().strip():
        raise ValueError("different manifest")
    panel = {}
    for name, digest in json.loads(manifest)["sha256"].items():
        body = (root / name).read_bytes()
        if sha(body) != digest:
            raise ValueError(f"unverified {name}")
        if name in (PUBLIC, PRIVATE):
            panel[name] = list(map(json.loads, body.splitlines()))
    return list(zip(panel[PUBLIC], panel[PRIVATE], strict=True))
