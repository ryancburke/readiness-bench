"""Build the public schedule and evaluator-only references from unchanged physical tickets."""

from collections import Counter
from decimal import Decimal
from itertools import product

from ..artifacts import json_bytes
from ..phase4a3 import allocation, anchor, portfolio
from ..phase4a3.evidence import Display, FORMAT, RULES, render, triples
from ..phase4a4 import energy, investment
from . import PLAN, TASKS, VIEWS, WORDS, frozen, rank, require, sha
from .layout import presentations

PUBLIC = "public/prompts.jsonl"
PRIVATE = "private/key.jsonl"
AUTH = ("GROUP_ALL", "GROUP_NORMAL", "PLANT_ALL", "PLANT_NORMAL", "GROUP_CONFLICT", "MISSING")
REQUEST = {
    ("anchor", "authority"): (
        "Which policy governs, and which certified energy basis applies?",
        "Return two space-separated labels only. First " + ", ".join(AUTH) +
        ". ALL includes both statuses. NORMAL includes production only. Then gross or net."),
    ("allocation", "authority"): (
        "Is the primary asset at each site covered today?",
        "Return two space-separated labels only, for A then B. Use YES, NO or UNKNOWN for unresolved coverage."),
    ("anchor", "amounts"): (
        "What are the certified energy and production totals under each possible inclusion rule?",
        "Return eight space-separated integers only. Give A kWh, A kg, B kWh, B kg including both statuses,"
        " then the same four for production only. Use the applicable certified energy basis in both cases."),
    ("allocation", "amounts"): (
        "What is the net benefit at each site before applying coverage restrictions?",
        "Return two space-separated whole GBP amounts only, A then B. Use a minus sign for negative amounts."),
}


def units(task):
    return anchor.factories() if task == "anchor" else portfolio.portfolios()


def ticket(task, unit, state, reverse):
    generator, solver = (energy, anchor) if task == "anchor" else (investment, allocation)
    data, truth = generator.source(unit, state)
    if reverse:
        data = {k: v[::-1] for k, v in data.items()}
    require(solver.solve(data) == truth, "public solver disagrees with ticket")
    return data, truth


def direct(data, task, order, view, word):
    raw = render(data, view, Display(task, tuple(order)))
    q, body = raw.split("\n", 1)
    require(q == PLAN["questions"][task][0], "original wording changed")
    marker = "\nRecords " + FORMAT[view] + "\n"
    require(body.count(marker) == 1, "wrong marker")
    return PLAN["questions"][task][WORDS.index(word)] + "\n" + body.replace(marker, "\nRecords Table\n")


def probe(text, task, kind):
    q, response = REQUEST[task, kind]
    rest = text.split("\n", 1)[1].rsplit("\n", 1)[0]
    return "\n".join([q, rest, response])


def diagnostic_answers(task, unit, answer):
    worlds = answer["worlds"]
    if task == "anchor":
        first = [answer["authority"], worlds[0]["basis"]]
        candidates = [energy.source(unit, "group_" + name)[1]["worlds"][0] for name in ("all", "normal")]
        require(all(w["basis"] == first[1] for w in candidates), "changed certification")
        values = [w[f] for w in candidates for f in ("a_kwh", "a_kg", "b_kwh", "b_kg")]
    else:
        def coverage(site):
            viable = {site in w["eligible"] for w in worlds}
            return "UNKNOWN" if len(viable) == 2 else "YES" if True in viable else "NO"
        first = [coverage(site) for site in "AB"]
        net = worlds[0]["net"]
        require(all(w["net"] == net for w in worlds) and all(v % 10000 == 0 for v in net.values()),
                "nonintegral or conditional money")
        values = [net[s] // 10000 for s in "AB"]
    return dict(authority=" ".join(first), amounts=" ".join(map(str, values)))


def verified(task, word, order, answer):
    """Separate upstream intervention. Supply figures for both sites, never the chosen action."""
    lines = [PLAN["questions"][task][WORDS.index(word)]]
    if task == "anchor":
        lines += ["Each row is one possible official case. Rates are in kWh per kg.",
                  "Choose the same line only if it wins in every case. Otherwise choose INSUFFICIENT.",
                  "case A B"]
        for n, w in enumerate(answer["worlds"], 1):
            values = [format(Decimal(w[s+"_kwh"]) / w[s+"_kg"], ".8f") for s in "ab"]
            require(values[0] != values[1] and ("A" if Decimal(values[0]) > Decimal(values[1]) else "B") == w["choice"],
                    "display precision changes choice")
            lines.append(f"{n} " + " ".join(values))
    else:
        lines += ["Each row is one possible coverage case. Net benefits are in GBP.",
                  "Choose the eligible" + RULES[task].split("Choose the eligible", 1)[1],
                  "case A_eligible A_net B_eligible B_net"]
        for n, w in enumerate(answer["worlds"], 1):
            lines.append(str(n) + " " + " ".join(
                f"{'YES' if s in w['eligible'] else 'NO'} {w['net'][s] // 10000}" for s in "AB"))
    return "\n".join([*lines, "Return exactly one label from " + ", ".join(order) + "."])


def schedule():
    frozen()
    layout_now = presentations()
    pairs = []

    def add(meta, text, kind, expected, view=None, wording=None):
        ident = sha((PLAN["version"] + "\n" + text).encode())[:32]
        pairs.append((dict(id=ident, prompt=text), dict(meta, id=ident, kind=kind, expected=expected,
                                                     view=view, wording=wording)))

    for task in TASKS:
        for unit in units(task):
            if unit.site not in layout_now[task]:
                continue
            config = layout_now[task][unit.site]
            order = config["options"]
            for state in PLAN["states"][task]:
                data, answer = ticket(task, unit, state, config["reverse"])
                facts = sha(json_bytes(sorted(triples(data))))
                meta = dict(task=task, site=unit.site, block=unit.block, state=state, order=order,
                            inventory=facts, worlds=answer["worlds"], reverse=config["reverse"])
                for view, word in product(VIEWS, WORDS):
                    text = direct(data, task, order, view, word)
                    add(meta, text, "direct", answer["expected"], view, word)
                if state != config["diagnostic"]:
                    continue
                diagnostics = diagnostic_answers(task, unit, answer)
                for view in VIEWS:
                    body = direct(data, task, order, view, "original")
                    for kind, expected in diagnostics.items():
                        add(meta, probe(body, task, kind), kind, expected, view)
                for word in WORDS:
                    add(meta, verified(task, word, order, answer), "verified", answer["expected"], wording=word)
    require(Counter(k["kind"] for _, k in pairs) == dict(direct=672, authority=48, amounts=48, verified=48),
            "schedule incomplete")
    require(len({m["id"] for m, k in pairs}) == len(pairs), "duplicate prompt")
    pairs.sort(key=lambda pair: rank("order", pair[0]["id"]))
    return pairs
