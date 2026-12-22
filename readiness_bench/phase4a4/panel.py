"""Scored core, scored mechanism contrasts and separately identified diagnostic panels."""

from dataclasses import replace
from itertools import product

from ..phase4a3 import allocation, anchor, panel as prior, portfolio
from ..phase4a3.audit import index
from . import GUIDES, PLAN, PREVIOUS, RISK, VERSION, VIEWS, frozen, require, sha, stream
from . import energy, investment

N_CORE = 48*(len(PLAN["anchor"]) + len(PLAN["allocation"]))*len(VIEWS)*len(GUIDES)
N_MECHANISM = 48*(2*len(PLAN["plant_cross"]) + 2 + len(PLAN["network_match"]))*len(VIEWS)*len(GUIDES)
N_TOTAL = N_CORE + N_MECHANISM + 48*3*(2*4 + 2*4 + 3 + 8) + 2688 + 144 + 1904 + 112 + 648


def mechanism(k):
    return ((k["family"] == "priority" and k["variant"] in PLAN["plant_cross"])
            or (k["family"] == "revision" and k["variant"] == PLAN["revision_match"])
            or (k["family"] == "network" and k["state"] in PLAN["network_match"]))


def grid(unit, state, family, variant, data, style, truth):
    for guide in GUIDES:
        yield from prior.checked(unit, state, family, variant, data, replace(style, guide=guide), truth)


def generate(unit, task):
    is_energy = task == "anchor"
    source = energy.source if is_energy else investment.source
    solver = anchor if is_energy else allocation
    style = (anchor if is_energy else portfolio).display(unit)
    diagnostic = (unit.site - 1) % 6 == 0
    for state in PLAN[task]:
        data, answer = source(unit, state)
        yield from grid(unit, state, "matched", "core", data, style, answer)
        if diagnostic:
            yield from prior.probes(unit, state, data, style, answer)
            if state in ("group_all", "group_normal", "covered", "unknown", "uneconomic", "expired"):
                yield from prior.controls(unit, state, data, style, answer)
        for mode, view in product(("join", "totals"), ("L4", "L5")):
            yield from prior.checked(unit, state, "service", mode, data, style, answer, [view],
                                     solver.service(data, mode))
        if not is_energy:
            continue
        if state.startswith("plant"):
            for name in PLAN["plant_cross"] + PLAN["priority"]:
                other, truth = source(unit, state, name)
                args = (unit, state, "priority", name, other, style, truth)
                if name in PLAN["plant_cross"]:
                    yield from grid(*args)
                else:
                    yield from prior.checked(*args, RISK)
        if state.startswith("group"):
            for name in PREVIOUS["revision"]:
                other, truth = source(unit, state, name)
                args = (unit, state, "revision", name, other, style, truth)
                if name == PLAN["revision_match"]:
                    yield from grid(*args)
                else:
                    yield from prior.checked(*args, RISK)
                if diagnostic and state == "group_all" and name == "uncertified":
                    yield from prior.probes(unit, name, other, style, truth)
    if is_energy:
        for name in PREVIOUS["repair"]:
            data, answer = source(unit, "group_all", name)
            yield from prior.checked(unit, "group_all", "repair", name, data, style, answer, RISK)
    else:
        for name in PLAN["network_match"] + PREVIOUS["network"]:
            data, answer = source(unit, name)
            args = (unit, name, "network", name, data, style, answer)
            if name in PLAN["network_match"]:
                yield from grid(*args)
            else:
                yield from prior.checked(*args, RISK)


def build():
    frozen()
    schedule = []
    for task, units in (("anchor", anchor.factories()), ("allocation", portfolio.portfolios())):
        for unit in units:
            for m, k in generate(unit, task):
                # The inherited grammar and solver validate every rendering. Use a new ID namespace.
                ident = sha((VERSION + "\n" + m["prompt"]).encode())[:32]
                schedule.append((dict(m, id=ident), dict(k, id=ident)))
    require(len(index(schedule)) == N_TOTAL, f"unexpected schedule length {len(schedule)}")
    stream("schedule").shuffle(schedule)
    return schedule
