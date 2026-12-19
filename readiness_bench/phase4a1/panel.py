"""Build a versioned offline panel. Recompute the whole panel before trusting a replay."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from ..phase4a.render import Display, graph
from .cases import expected, items
from .diagnostics import design, procedures, require, validate_links
from .generate import PLAN, ROOT, VIEWS, sites, stream
from .reference import check, solve
from .text import decode, prompt

PUBLIC = "prompts.jsonl"
PRIVATE = "private/key.jsonl"
LINKS = "private/contrasts.jsonl"
PROOF = ROOT.parents[1] / "docs" / "phase4a1-evidence"


def checked(text, item, view, target, *, decoder=decode):
    case = decoder(text)
    parsed = case.parsed
    require(case.notices_first == (item.variant == "position"), "unexpected evidence location")
    require((case.task, parsed.view, parsed.facts, case.reversed_rules) ==
            (item.task, view, item.data, item.reverse), "visible round trip failed")
    require(parsed.names == item.display.names and parsed.lower == item.display.lower
            and parsed.steps == item.display.steps, "wrong labels, direction or guidance")
    if item.task == "action":
        require(parsed.order == item.display.order, "incorrect option order")
    require(check(parsed.facts) == item.source and solve(case) == target,
            "visible evidence differs from physical source")
    return parsed


def build() -> dict[str, bytes]:
    def core_links(site, task, rows):
        return validate_links(rows) if task in ("action", "authority") else ()

    return assemble(sites(), PLAN, design, items, core_links)


def assemble(factories, plan, audit_design, enumerate_items, links_for, *, decoder=decode,
             additional_source=None, audit_links=None) -> dict[str, bytes]:
    """Shared compiler. Each version supplies its own generator, reader and contrast contract."""
    audit = audit_design(factories)
    require(plan["generation_budget"] == 0 and len(factories) == plan["factories"]
            and tuple(plan["views"]) == VIEWS, "design drift")
    pairs, sources, contrasts, rows = [], [], [], []
    inventories, ids = {}, set()
    sizes, actions = Counter(), Counter()
    witnesses = defaultdict(Counter)
    for site in factories:
        source = dict(site=site.number, near_rule=site.near, events=[
            dict(id=r.id, day=r.day, kg=r.kg, kwh=r.kwh, status=r.status, line=line, delayed_line=delayed)
            for r, line, delayed in zip(site.base.runs, site.lines, site.delayed, strict=True)])
        if additional_source:
            source.update(additional_source(site))
        sources.append(source)
        indexed = defaultdict(dict)
        for item in enumerate_items(site):
            target = expected(item)
            style = item.display
            guidance = "steps" if style.steps else "goal"
            inventory = sorted(graph(item.data, Display("ABI")))
            digest = sha(json_bytes(inventory))
            inventories[digest] = inventory
            linked = {}
            for view in VIEWS:
                text = prompt(item.data, view, style, item.reverse, item.task,
                              notices_first=item.variant == "position")
                parsed = checked(text, item, view, target, decoder=decoder)
                if view in ("L5", "EDGE"):
                    linked[view] = parsed.triples
                ident = sha(json_bytes([plan["version"], text]))[:32]
                require(ident not in ids, "duplicate prompt or ID")
                ids.add(ident)
                public = dict(id=ident, prompt=text)
                private = dict(id=ident, site=site.number, task=item.task, state=item.state,
                               variant=item.variant, guidance=guidance, view=view, expected=target,
                               authority=item.source.authority, parent=item.data.parent, inventory=digest,
                               worlds=[w._asdict() for w in item.source.worlds])
                pairs.append((public, private))
                sizes[item.task] += 1
                indexed[item.task, view, guidance][item.state, item.variant] = (text, private)
                if item.task == "action" and item.variant == "base":
                    actions[target] += 1
                    if view == "L5" and guidance == "goal":
                        rows.append((parsed.facts, item.reverse, target))
            require(linked["L5"] == linked["EDGE"], "different graph assertions")
        for (task, view, guidance), group in indexed.items():
            for link in links_for(site, task, group):
                contrasts.append(dict(task=task, site=site.number, view=view, guidance=guidance, **link))
                if view == "L5" and guidance == "goal":
                    witnesses[f"{task}.{link['kind']}"]["changed" if link["changes"] else "stable"] += 1

    require(actions == {"A": 4032, "B": 4032, "INSUFFICIENT": 2688}, "action imbalance")
    require(witnesses["action.parent"] == {"changed": 48, "stable": 48}
            and witnesses["action.reinterpret"] == {"changed": 96, "stable": 96}
            and witnesses["action.expiry"] == {"changed": 96, "stable": 96}
            and witnesses["action.cause"] == {"stable": 96}
            and witnesses["authority.cause"] == {"changed": 96}, "counterfactual gate failed")
    diagnostics = procedures(rows)
    require(diagnostics["cases"] == 768 and all(v["matches"] < 768 for k, v in
            diagnostics["outcomes"].items() if k != "correct"), "procedure escaped discrimination")
    if audit_links:
        audit_links(contrasts)
    stream("schedule" if plan == PLAN else plan["version"]+"/schedule").shuffle(pairs)
    messages, keys = zip(*pairs, strict=True)
    data = {PUBLIC: jsonl(messages), PRIVATE: jsonl(keys), LINKS: jsonl(contrasts),
            "private/physical.jsonl": jsonl(sources),
            "private/inventory.jsonl": jsonl(dict(id=k, triples=v) for k, v in sorted(inventories.items()))}
    manifest = dict(version=plan["version"], design=plan, models_invoked=0, human_responses=0, design_checks=audit,
                    unique_texts=len(ids), by_task=dict(sizes), verified_graph_pairs=len(ids)//len(VIEWS),
                    inventories=len(inventories), base_action_keys=dict(actions), linked_comparisons=len(contrasts),
                    goal_pairs_per_view=dict(witnesses), deterministic_base_checks_per_view=diagnostics,
                    sha256={k: sha(v) for k, v in data.items()})
    data["manifest.json"] = json_bytes(manifest, pretty=True)
    return data


def pinned(raw: bytes, pins=ROOT) -> dict:
    require(sha(raw) == (pins/"manifest.sha256").read_text().strip(), "unrecognised 4A.1 manifest")
    return json.loads(raw)


def checked_bytes(root: Path, name: str) -> bytes:
    path = root/name
    require(not root.is_symlink() and not path.is_symlink() and not path.parent.is_symlink(),
            "cannot verify symlinked panel")
    return path.read_bytes()


def verify(root: Path, *, create=False, builder=build, pins=ROOT) -> dict:
    if create and (root.exists() or root.is_symlink()):
        raise FileExistsError(root)
    data = builder()
    result = pinned(data["manifest.json"], pins)
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root/"private").mkdir(mode=0o700)
        for name, raw in data.items():
            write_new(root/name, raw)
    for name, raw in data.items():
        require(checked_bytes(root, name) == raw, f"content mismatch in {name}")
    return result


def load(root: Path, *, pins=ROOT):
    manifest = pinned(checked_bytes(root, "manifest.json"), pins)
    files = {}
    for name, digest in manifest["sha256"].items():
        raw = checked_bytes(root, name)
        require(sha(raw) == digest, f"content mismatch in {name}")
        if name in (PUBLIC, PRIVATE, LINKS):
            files[name] = list(map(json.loads, raw.splitlines()))
    return list(zip(files[PUBLIC], files[PRIVATE], strict=True)), files[LINKS]
