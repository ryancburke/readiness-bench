"""Compile the review panel, auditing public evidence against the private event tickets."""

from collections import Counter
from dataclasses import replace
from itertools import product
from pathlib import Path

from ..artifacts import json_bytes, jsonl, write_new
from ..experiment.pilot import sha
from ..phase4a.domain import RULES
from ..phase4a.render import Display, graph
from ..phase4a1.cases import Item, altered, expected, source
from ..phase4a1.reference import Result
from . import GUIDES, PLAN, PROOF, STATES, SUPPLIED, VERSION, VIEWS, require, stream
from .closure import closure
from .generate import Factory, factories
from .services import LOGS, disputed, resolve, service
from .text import Membership, history, parse, render


def anchor(site: Factory, state: str, guide: str) -> Item:
    f = site.state(state)
    return Item("action", state, "core", f, replace(site.style, steps=guide == "steps"),
                site.reverse, source(state, site.truth(f)))


def intervention(item: Item, site: Factory, h: Membership, name: str):
    if name == "membership":
        # Move the shared boundary from today to tomorrow or vice versa.
        h = replace(h, boundary=2*item.data.report+1-h.boundary)
        other = "G2" if item.data.parent == "G1" else "G1"
        f = replace(item.data, parent=other)
        [rule] = [n.rule for n in f.notices if n.scope == other and n.start <= f.report < n.end]
        truth = source("group_"+rule.lower(), site.truth(f))
        return replace(item, variant=name, data=f, source=truth), h
    if name == "wording":
        return replace(item, variant=name), h
    return altered(item, site, name), h


def views(site, item, h, levels=VIEWS):
    """Check assertion multiplicity, dated links and the independently parsed evidence."""
    graph_edges = None
    for view in levels:
        alt = site.alternate != (item.variant == "wording")
        text = render(item.data, h, view, item.display, item.reverse, alt,
                      task=item.task if item.variant not in RULES else item.variant,
                      position=item.variant == "position")
        case, observed, condition, edges = parse(text)
        p = case.parsed
        require((p.view, p.facts, observed, p.names, p.steps, p.lower, case.task) ==
                (view, item.data, h, item.display.names, item.display.steps, item.display.lower, item.task),
                "presentation changed facts")
        require(condition == (item.variant if item.variant in RULES else None)
                and case.reversed_rules == item.reverse
                and case.notices_first == (item.variant == "position"), "unexpected control")
        require(case.task != "action" or item.display.order == p.order, "option drift")
        if view == "L5":
            graph_edges = edges
        if view == "EDGE" and graph_edges is not None:
            require(graph_edges == edges and len(set(edges)) == len(edges), "graph mismatch")
        inventory = [t for t in graph(p.facts, Display("ABI")) if t[:2] != ("P1", "parent")]
        digest = sha(json_bytes([VERSION, sorted(inventory), sorted(observed.rows())]))
        yield view, text, digest


def checked(site, item, view, text, digest, family, variant):
    target = dict(authority=item.source.authority, expected=expected(item), task=item.task,
                  worlds=[w._asdict() for w in item.source.worlds])
    require(resolve(text) == target, "source and visible reader disagree")
    ident = sha(json_bytes([VERSION, text]))[:32]
    key = dict(id=ident, site=site.site, block=site.block, state=item.state, view=view, family=family,
               variant=variant, guidance="steps" if item.display.steps else "goal", inventory=digest,
               reversal=site.truth(site.facts)[0].choice != site.truth(site.facts)[1].choice, **target)
    return dict(id=ident, prompt=text), key


def quality(site, item, text):
    rng = stream("uncertain", site.site)
    r = rng.choice(item.data.runs)
    values = rng.sample((rng.randint(20, 90), rng.randint(200, 320)), 2)
    observed = []
    for amount in values:
        runs = tuple(x._replace(kwh=amount) if x.id == r.id else x for x in item.data.runs)
        [world] = source(item.state, site.truth(replace(item.data, runs=runs))).worlds
        observed.append(world)
    for i, status in enumerate(LOGS):
        # The pending case is common to both audit resolutions. No secret preferred log.
        public = disputed(text, r.id, *values, status)
        choices = tuple(observed) if i == 0 else (observed[i-1],)
        entry = replace(item, source=Result(item.source.authority, choices))
        yield checked(site, entry, "L4", public, sha(public.encode()), "repair", status)


def generate(site):
    h = history(site.facts, site.boundary, site.old_first)
    for state, guide in product(STATES, GUIDES):
        item = anchor(site, state, guide)
        for v, t, d in views(site, item, h):
            yield checked(site, item, v, t, d, "matched", "core")
            if v == "L4" and guide == "goal":
                for mode in ("join", "totals"):
                    yield checked(site, item, v, service(t, mode == "totals"), d, "service", mode)
                if state == "group_all":
                    yield from quality(site, item, t)
        if not site.diagnostic or guide != "goal":
            continue
        if state in SUPPLIED[:2]:
            for name in PLAN["control_variants"]:
                control, dates = intervention(item, site, h, name)
                for v, t, d in views(site, control, dates):
                    yield checked(site, control, v, t, d, "control", name)
        tasks = [("authority", item.source), ("metric", item.source)] if state in SUPPLIED else [
            ("authority", item.source), *((w.rule, Result("ASSUMED_"+w.rule, (w,))) for w in item.source.worlds)]
        for name, result in tasks:
            probe = replace(item, task="authority" if name == "authority" else "metric",
                            display=replace(item.display, steps=False), source=result, variant=name)
            for v, t, d in views(site, probe, h):
                yield checked(site, probe, v, t, d, "probe", name)


def compile_panel():
    sites = factories()
    rows, physical = [], []
    for site in sites:
        rows.extend(generate(site))
        physical.append(dict(site=site.site, generator=site.block, tickets=[
            dict(**r._asdict(), line=line) for r, line in zip(site.facts.runs, site.lines, strict=True)],
            membership_boundary=site.boundary, parent=site.facts.parent,
            alternative_wording=site.alternate, rule_gaps=site.gaps, diagnostic=site.diagnostic))
    stream("schedule").shuffle(rows)
    public, keys = zip(*rows, strict=True)
    require(len({k["id"] for k in keys}) == len(rows), "duplicated text or id")
    files = {"prompts.jsonl": jsonl(public), "private/key.jsonl": jsonl(keys),
             "private/physical.jsonl": jsonl(physical)}
    manifest = dict(version=VERSION, design=PLAN, previous=closure(), factories=len(sites),
                    prompts=len(keys), families=Counter(k["family"] for k in keys),
                    tasks=Counter(k["task"] for k in keys), model_calls=0, human_responses=0,
                    sha256={k: sha(raw) for k, raw in files.items()})
    return rows, files, manifest


def materialize(root: Path, *, create=False):
    rows, files, manifest = compile_panel()
    files["manifest.json"] = json_bytes(manifest, pretty=True)
    require(files["manifest.json"] == (PROOF/"manifest.json").read_bytes(), "review manifest mismatch")
    if create:
        root.mkdir(exist_ok=False, parents=True)
        (root/"private").mkdir(mode=0o700)
    for name, raw in files.items():
        path = root/name
        if create:
            write_new(path, raw)
        else:
            require(not (root.is_symlink() or path.parent.is_symlink() or path.is_symlink())
                    and path.read_bytes() == raw, f"unverified {name}")
    return rows, manifest
