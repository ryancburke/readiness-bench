"""Counterfactual records and expected outcomes from the original physical tickets."""

from ..phase4a3 import allocation, anchor, portfolio
from ..phase4a3.evidence import rows
from ..phase4a4 import energy, investment
from . import BASE, PLAN, require


def factory(u, state):
    if state in BASE["states"]["anchor"]:
        return energy.source(u, state)
    edit, rule = state.split("_")
    if edit == "late":
        return energy.source(u, "group_" + rule, "published_late")
    if edit == "sham":
        data, answer = energy.source(u, "group_" + rule)
        # Only the superseded release changes. Leave the governing release alone.
        data["Revision"] = rows(*[
            (i, metric, owner, answer["worlds"][0]["basis"] if start == "1" else basis,
             start, end, published, status)
            for i, metric, owner, basis, start, end, published, status in data["Revision"]])
        return data, answer
    require(edit in ("window", "future"), "unknown notice edit")
    data, answer = energy.source(u, "plant_" + rule)
    day = u.facts.report
    notices = []
    for i, scope, start, end, code in data["Notice"]:
        if scope == "P1" and int(start) <= day < int(end):
            end = day + 11
            if edit == "future":
                start = day + 1
        notices.append((i, scope, start, end, code))
    data["Notice"] = rows(*notices)
    if edit == "future":
        # Recover the parent rule from the 4A.4 construction stratum, not from the edited Notice.
        batch, index = divmod((u.site - 1) % 24, 6)
        parent = ((index + 2 * (batch >= 2)) % 4) // 2
        _, answer = energy.source(u, ("group_all", "group_normal")[parent])
    return data, answer


def boost(u, ticket, data):
    """Add the shared recoverable kWh to one high-site primary batch before either link edit."""
    physical = portfolio.stream("physical", u.site)
    kwh, *_ = portfolio.amounts(physical)
    primary = physical.sample(("X1", "X2", "X3"), 3)[0]
    pct, = (int(r[2]) for r in data["Asset"] if r[0] == primary)
    extra, rem = divmod(kwh[2] * 100, pct)
    require(rem == 0 and primary != ticket.common, "non-integral primary boost")
    focus = next(r[0] for r in data["Batch"] if r[1] == primary)
    data["Batch"] = rows(*[(i, x, mix, int(actual) + (extra if i == focus else 0))
                            for i, x, mix, actual in data["Batch"]])


def portfolio_case(u, state):
    if state in ("pending_backup", "robust_backup", "incomplete_backup"):
        base = {"pending_backup": "unknown", "robust_backup": "robust",
                "incomplete_backup": "incomplete"}[state]
        data, _ = investment.source(u, base)
        alternate = investment.ticket(u).targets[2]
        data["Contract"] = rows(*[(i, code, start, 45 if code == alternate else end, pub, status)
                                  for i, code, start, end, pub, status in data["Contract"]])
        # Both sites now qualify independently of the unconfirmed path.
        _, answer = investment.source(u, "downtime" if base == "robust" else "covered")
        return data, answer
    if state not in ("lead", "lead_loss", "loss_high", "loss_low"):
        return investment.source(u, state)
    t = investment.ticket(u)
    high, low = t.high, investment.OTHER[t.high]
    data, _ = investment.source(u, "lose_high" if state == "lead_loss" else "covered")
    net = {high: t.centre + t.margin, low: t.centre}
    winner = high
    if state in ("lead", "lead_loss"):
        boost(u, t, data)
        if state == "lead":
            net[high] += t.shared[high]
    else:
        losing = high if state == "loss_high" else low
        winner = investment.OTHER[losing]
        data["Site"] = rows(*[(s, x, fee, int(cost) + (net[s] + 1 if s == losing else 0))
                              for s, x, fee, cost in data["Site"]])
        net[losing] = -1
    return data, dict(expected=winner, worlds=[dict(eligible=["A", "B"], choice=winner,
                                                    net={s: v*10000 for s, v in net.items()})])


def case(task, u, state, reverse):
    require(state in BASE["states"][task] + PLAN["added"][task], "unplanned state")
    source, solver = (factory, anchor) if task == "anchor" else (portfolio_case, allocation)
    data, answer = source(u, state)
    if reverse:
        data = {field: records[::-1] for field, records in data.items()}
    require(solver.solve(data) == answer, f"source disagreement {task} {u.site} {state}")
    return data, answer


def component(task, u, state, answer, kind):
    if task == "anchor":
        basis = answer["worlds"][0]["basis"]
        if kind == "authority":
            return answer["authority"] + " " + basis
        # The old totals helper assumes the original basis. Late releases require new totals.
        edit = "published_late" if state.startswith("late_") else "core"
        both = [energy.source(u, "group_" + name, edit)[1]["worlds"][0] for name in ("all", "normal")]
        require(all(w["basis"] == basis for w in both), "wrong basis for totals")
        return " ".join(str(w[f]) for w in both for f in ("a_kwh", "a_kg", "b_kwh", "b_kg"))
    worlds = answer["worlds"]
    if kind == "amounts":
        net = worlds[0]["net"]
        require(all(w["net"] == net for w in worlds) and all(v % 10000 == 0 for v in net.values()),
                "conditional or fractional benefit")
        return " ".join(str(net[s] // 10000) for s in "AB")
    def coverage(s):
        possible = {s in w["eligible"] for w in worlds}
        return "UNKNOWN" if len(possible) > 1 else "YES" if True in possible else "NO"
    return " ".join(map(coverage, "AB"))
