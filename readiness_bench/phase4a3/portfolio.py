"""Independent allocation tickets. Values come from physical recovery estimates, not path queries."""

from dataclasses import dataclass
from itertools import permutations

from . import PLAN, require, stream
from .evidence import Display, rows


@dataclass(frozen=True)
class Portfolio:
    site: int
    block: str
    high: str
    order: tuple[str, ...]
    day: int


def portfolios():
    """Each option appears in each slot under each winner, within each routing block."""
    for b, block in enumerate(PLAN["allocation_blocks"]):
        rng = stream("options", block)
        schedule = []
        for i, tail in enumerate(rng.sample(list(permutations(("B","NONE","REVIEW"))), 6)):
            order = ("A", *tail)
            for k in range(4):
                schedule.append(("A" if i < 3 else "B", order[k:]+order[:k]))
        rng.shuffle(schedule)
        for j, (high, order) in enumerate(schedule):
            yield Portfolio(1+24*b+j, block, high, order, rng.randint(17, 26))


def display(port: Portfolio):
    return Display("allocation", port.order, alternate=port.site%2 == 0)


def amounts(rng):
    """Draw physical recoveries in kWh. Keep a positive pair within one repeated shared benefit."""
    for _ in range(2000):
        kwh = [rng.randrange(140, 540)*100 for _ in range(2)] + [rng.randrange(90, 230)*100]
        tariff = rng.sample(range(14, 33), 2)
        visit = [rng.randrange(8, 41)*100 for _ in range(2)]
        outage = [rng.randrange(6, 40)*100 for _ in range(2)]
        net = [(kwh[i]+kwh[2])*tariff[i]//100-visit[i]-outage[i] for i in range(2)]
        if (net[1] > 0 and 50 < net[0]-net[1] < kwh[2]*tariff[1]//100
                and (kwh[0]+kwh[2])*2//100-visit[0]-outage[0] < net[1]):
            return kwh, tariff, visit, outage, net
    raise ValueError("unfilled portfolio stratum")


def source(port: Portfolio, state: str):
    """Build public tables from construction tickets. Use separate, direct one-slot optimisation."""
    require(state in PLAN["allocation_states"]+PLAN["network"], "unknown portfolio intervention")
    rng = stream("physical", port.site)
    day = port.day
    sites = (port.high, "A" if port.high == "B" else "B")
    kwh, price, inspection, downtime, net = amounts(rng)
    assets = rng.sample(("X1","X2","X3"), 3)
    classes = rng.sample(("K1","K2","K3","K4","K5"), 5)
    families = rng.sample(("F1","F2","F3","F4","F5"), 5)
    targets = classes if port.block == "direct" else families

    # Private ledger adjustments precede the projection. Every net value is in integer pounds.
    if state in ("robust", "downtime", "tie"):
        margin = 1 if port.site%2 else max(1,net[1]//3)
        shift = net[0]-net[1]+(0 if state == "tie" else margin)
        downtime[0] += shift
        net[0] -= shift
    if state == "uneconomic":
        for i in (0,1):
            shortfall = i if port.site%2 else max(1,net[i]//4)
            downtime[i] += net[i]+shortfall
            net[i] = -shortfall
    if state == "tariff":
        net[0] -= (price[0]-2)*(kwh[0]+kwh[2])//100
    unknown = state in ("unknown","incomplete","robust")
    excluded = state in ("expired","complete","revoked","neither_covered")
    eligible = [False, True] if unknown else [not excluded]
    neither = state == "neither_covered"

    def project(kind, entries):
        order = list(entries)
        stream("records", port.site, kind).shuffle(order)
        return rows(*[(f"{kind[:2]}{j}", *row) for j, row in enumerate(order, 1)])

    data = {"Plan": rows(("D1", day))}
    data["Site"] = rows(*sorted((s, assets[i], inspection[i], downtime[i]) for i,s in enumerate(sites)))
    # Primary equipment and one common upstream asset. An expired link is a distractor.
    links = [(s, a, 1, 45) for i,s in enumerate(sites) for a in (assets[i], assets[2])]
    links.append((sites[1],assets[2],day-3,45 if state == "shared_twice" else day))
    links.append((sites[0],assets[2],day-3,day))
    data["Link"] = project("Link", links)
    equipment, batches = [], []
    for asset, recovery in zip(assets,kwh,strict=True):
        base, pct = rng.randrange(3,10), rng.choice((20,25,40,50,80))
        equipment.append((asset,base,pct))
        # Two product-equivalent batches. One may be below baseline.
        excess, remainder = divmod(100*recovery, pct)
        require(not remainder, "non-integral source ticket")
        x, y = rng.randrange(900,3700), rng.randrange(900,3700)
        first = rng.randint(-base*x//2, excess//2)
        batches.extend([(asset,x,base*x+first), (asset,y,base*y+excess-first)])
    data["Asset"] = rows(*sorted(equipment))
    data["Batch"] = project("Batch", batches)
    paths = [(assets[0], classes[0], 1, 45), (assets[1], classes[1], 1, 45),
             (assets[0], classes[2], 2, 45), (assets[2], classes[3], 1, 45)]
    paths.extend([(assets[1], classes[4], 2, 45), (assets[0], classes[3], 1, day),
                  (assets[1], classes[3], 1, day)])
    data["Route"] = project("Route", paths)
    if port.block == "chain":
        data["Bridge"] = project("Bridge", [(c, f, 1, 45) for c, f in zip(classes, families, strict=True)])
    data["Register"] = project("Register", [(t, "no" if state=="incomplete" and i==0 else "yes")
                                             for i,t in enumerate(targets)])
    status = "pending" if state in ("unknown","robust") else "revoked" if state=="revoked" else "active"
    end = day if state in ("expired","backup","neither_covered") else 45
    contracts = [(targets[1],1,day if neither else 45,2,"active"), (targets[2],2,45 if state=="backup" else day,3,"active"),
                 (targets[3],1,45,2,"revoked" if state=="decoy" else "active")]
    contracts.append((targets[4],2,day,3,"active"))
    if state not in ("complete","incomplete"):
        contracts.append((targets[0],1,end,2,status))
    data["Contract"] = project("Contract", contracts)
    tariffs = [(s, price[i],1,45,2) for i,s in enumerate(sites)]
    tariffs.append((sites[0], 2, day-2,45, day if state=="tariff" else day+1 if state=="late_tariff" else day+4))
    tariffs.append((sites[1], 2, day-2,45, day+4))
    data["Tariff"] = project("Tariff", tariffs)

    # Work directly from intended slots and physical net tickets, without using rendered connections.
    amounts_by_site = {s: net[i]*10000 for i,s in enumerate(sites)}
    possibilities = []
    for high_allowed in eligible:
        active = [] if neither else sorted(sites if high_allowed else sites[1:])
        if neither or max(net if high_allowed else net[1:]) <= 0:
            action = "NONE"
        elif not high_allowed or net[1] > net[0]:
            action = sites[1]
        elif net[0] > net[1]:
            action = sites[0]
        else:
            action = "REVIEW"
        possibilities.append(dict(eligible=active, net=amounts_by_site, choice=action))
    expected = possibilities[0]["choice"]
    if len(possibilities) > 1 and possibilities[1]["choice"] != expected:
        expected = "REVIEW"
    return data, dict(worlds=possibilities, expected=expected)
