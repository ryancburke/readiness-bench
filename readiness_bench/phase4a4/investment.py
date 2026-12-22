"""Investment tickets with the same physical batches as 4A.3 and new, paired cash flows."""

from dataclasses import dataclass
from functools import lru_cache

from ..phase4a3 import portfolio
from ..phase4a3.evidence import Data, rows
from ..phase4a3.portfolio import Portfolio
from . import PLAN, PREVIOUS, require, stream

OTHER = {"A": "B", "B": "A"}


@dataclass(frozen=True)
class Ticket:
    high: str
    common: str
    targets: tuple[str, ...]
    original: dict[str, int]
    shared: dict[str, int]
    reduced_tariff: int
    centre: int
    margin: int
    losses: dict[str, int]


@lru_cache(maxsize=48)
def ticket(unit: Portfolio) -> Ticket:
    # Replay the pre-projection construction draws, never infer value or eligibility from the graph.
    physical = portfolio.stream("physical", unit.site)
    kwh, price, _, _, original = portfolio.amounts(physical)
    common = physical.sample(("X1", "X2", "X3"), 3)[2]
    classes = physical.sample(("K1", "K2", "K3", "K4", "K5"), 5)
    families = physical.sample(("F1", "F2", "F3", "F4", "F5"), 5)
    targets = classes if unit.block == "direct" else families
    sites = (unit.high, OTHER[unit.high])
    shared = {s: kwh[2]*price[i]//100 for i, s in enumerate(sites)}
    tariff_drop = (price[0]-2)*(kwh[0]+kwh[2])//100
    rng = stream("cash", unit.site)
    centre = original[1] - rng.randint(31, 400)
    # The same spread occurs with both pivotal and harmless missing coverage.
    cap = min(*shared.values(), centre, tariff_drop) - 1
    tier = (unit.site-1) % 6
    margin = 1 if tier == 0 else rng.randint(2, 60) if tier < 3 else rng.randint(150, cap)
    losses = {s: -rng.randint(2, 1800) for s in sites}
    if tier == 0:
        losses[sites[1]] = 0
    require(0 < margin <= cap, "unfilled cash flow band")
    return Ticket(unit.high, common, tuple(targets), dict(zip(sites, original, strict=True)),
                  shared, tariff_drop, centre, margin, losses)


def amounts(t: Ticket, state: str):
    """Choose downtime once. Tariff and installation changes affect only realised value."""
    high, low = t.high, OTHER[t.high]
    step = -1 if state in ("robust", "downtime") else 0 if state == "tie" else 1
    target = {high: t.centre + step*t.margin, low: t.centre}
    if state in ("uneconomic", "pending_none"):
        target = t.losses
    delta = {s: t.original[s]-target[s] for s in target}
    actual = target.copy()
    if state == "tariff":
        actual[high] -= t.reduced_tariff
    if state in ("lose_high", "lose_low"):
        site = high if state == "lose_high" else low
        actual[site] -= t.shared[site]
    return delta, actual


def coverage(t: Ticket, state: str):
    """Independent coverage authorisations, in absent then present order for uncertain sites."""
    hi, lo = t.high, OTHER[t.high]
    if state == "neither_covered":
        return [[]]
    if state in ("expired", "complete", "revoked", "switch"):
        return [[lo]]
    if state in ("unknown", "incomplete", "robust", "pending_none"):
        return [[lo], ["A", "B"]]
    if state in ("pending_other", "incomplete_other"):
        return [[hi], ["A", "B"]]
    return [["A", "B"]]


def project(data: Data, unit: Portfolio, t: Ticket, state: str, adjustment: dict[str, int]):
    costs = [(s, a, visit, int(outage)+adjustment[s]) for s, a, visit, outage in data["Site"]]
    require(min(row[-1] for row in costs) > 0, "negative downtime")
    data["Site"] = rows(*costs)
    if state in ("switch", "preserve", "pending_other", "incomplete_other"):
        # Swap high's first route with low's inactive or active route. Nothing else moves.
        a, b = t.targets[0], t.targets[4 if state == "switch" else 1]
        swap = {a: b, b: a}
        field = "Route" if unit.block == "direct" else "Bridge"
        data[field] = rows(*[(i, x, swap.get(y, y), start, end) for i, x, y, start, end in data[field]])
    if state in ("lose_high", "lose_low"):
        who = t.high if state == "lose_high" else OTHER[t.high]
        data["Link"] = rows(*[(i, s, a, start, unit.day if (s, a, start) == (who, t.common, "1") else end)
                             for i, s, a, start, end in data["Link"]])
    return data


def source(unit: Portfolio, state: str):
    require(state in PLAN["allocation"] + PREVIOUS["network"] + PLAN["network_match"], "unknown investment state")
    template = {"uneconomic": "covered", "downtime": "covered", "tie": "covered", "robust": "unknown",
                "switch": "covered", "preserve": "covered", "lose_high": "covered", "lose_low": "covered",
                "pending_other": "unknown", "pending_none": "unknown", "incomplete_other": "incomplete"}
    data, _ = portfolio.source(unit, template.get(state, state))
    t = ticket(unit)
    adjustment, actual = amounts(t, state)
    net = {s: 10000*v for s, v in actual.items()}
    worlds = []
    for eligible in coverage(t, state):
        positive = sorted((value, s) for s, value in actual.items() if s in eligible and value > 0)
        if len(positive) == 2 and positive[0][0] == positive[1][0]:
            action = "REVIEW"
        else:
            action = positive[-1][1] if positive else "NONE"
        worlds.append(dict(eligible=eligible, net=net, choice=action))
    expected = worlds[0]["choice"] if worlds[0]["choice"] == worlds[-1]["choice"] else "REVIEW"
    return project(data, unit, t, state, adjustment), dict(worlds=worlds, expected=expected)
