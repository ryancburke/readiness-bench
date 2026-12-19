"""Energy anchor. Event tickets establish truth before public policy and meter joins."""

from collections import Counter
from dataclasses import dataclass, replace
from itertools import product

from ..comparison.sites import ORDERS
from ..phase4a.domain import RULES, Assignment, Notice, Run
from ..phase4a1.generate import physical
from ..phase4a1.reference import check, line_answer
from ..phase4a1b.config import History
from ..phase4a2.generate import Factory, GAPS, make
from . import PLAN, VERSION, require, stream
from .evidence import Data, Display, rows


def factories():
    for b, block in enumerate(PLAN["anchor_blocks"]):
        for j, pair in enumerate(product("AB", repeat=2)):
            for k, order in enumerate(stream(block, pair).sample(ORDERS, 6)):
                i = 24*b + 6*j + k + 1
                gap = GAPS[(0, 1, 3, 2, 0, 3)[k] ^ j ^ b]
                yield make(i, block, pair, order, gap, k == 0, k%2 == 0, VERSION)


def display(site: Factory):
    order = tuple("INSUFFICIENT" if s == "I" else s for s in site.style.order)
    return Display("anchor", order, alternate=site.alternate)


def policy(site: Factory, state: str, edit: str) -> tuple[Data, str]:
    """The two parent cases differ only in the membership boundary. Match group date patterns."""
    rng = stream("registry", site.site)
    day, first = site.facts.report, site.facts.parent
    second = "G2" if first == "G1" else "G1"
    all_group = rng.choice((first, second))
    normal_group = second if all_group == first else first
    local = state.startswith("plant")
    rule = state.split("_")[-1].upper()
    want_all = (rule == "ALL") != local
    owner = all_group if want_all else normal_group
    boundary = day + int(first == owner)
    links = [(first, 1, boundary), (second, boundary, 21)]
    if not site.old_first:
        links.reverse()
    names = dict(zip(RULES, site.style.names, strict=True))
    start, stop = rng.randint(2, day-3), day+rng.choice((1, 2, 9))
    old = day-rng.randrange(2)
    entries = []
    for group in (first, second):
        active = "ALL" if group == all_group else "NORMAL"
        alt = "NORMAL" if active == "ALL" else "ALL"
        end1 = old if state == "missing" else stop
        end2 = stop if state == "conflict" else old
        if group == owner:
            if edit == "agree":
                active = rule
            if edit == "absent":
                end1 = old
            if edit in ("dispute", "duplicate"):
                end2 = stop
            if edit == "duplicate":
                alt = active
        elif edit == "irrelevant":
            end1 = day+1 if stop != day+1 else day+7
        entries.extend([(group, start, end1, names[active]), (group, start, end2, names[alt])])
    entries.extend([("P1", start, stop if local else old, names[rule if local else rng.choice(RULES)]),
                    ("P1", start, old, names[rng.choice(RULES)])])
    # Consume the same number of draws within membership pairs, then randomise IDs.
    rng.shuffle(entries)
    definitions = [(names["ALL"], "both"), (names["NORMAL"], "production")]
    if site.reverse:
        definitions.reverse()
    data = dict(Report=rows(("D1", "P1", day)),
                Membership=rows(*[(f"H{i}", "P1", *v) for i, v in enumerate(links, 1)]),
                Rule=rows(*definitions), Notice=rows(*[(f"N{i}", *v) for i, v in enumerate(entries, 1)]))
    authority = state.upper() if rule in RULES else "MISSING" if state == "missing" else "GROUP_CONFLICT"
    return data, authority


def revisions(site: Factory, edit: str):
    """The release ticket is distinct from the visible bitemporal records."""
    rng = stream("revision", site.site)
    day = site.facts.report
    batch, index = divmod(site.site-1, 6)
    gross = stream("basis", site.block, batch).sample([0, 1]*3, 6)[index]
    primary, legacy = ("gross", "net") if gross else ("net", "gross")
    # Change one condition on the release ticket. The predecessor stays in force otherwise.
    current = [primary, day-5, day+8, day-3, "certified"]
    if edit == "published_late":
        current[3] = day+1
    if edit == "future_start":
        current[1] = day+1
    if edit == "expired_revision":
        current[2] = day
    if edit in ("draft", "uncertified"):
        current[4] = "draft" if edit == "draft" else "pending"
    decoy = rng.choice([(legacy, day-2, day+8, day+1, "certified"),
                        (legacy, day-2, day+8, day-1, "draft"),
                        (legacy, day+1, day+8, day-1, "certified")])
    history = [(legacy, 1, day+8, 1, "certified"), tuple(current), decoy]
    rng.shuffle(history)
    versions = rows(*[(f"V{i}", "I1", "EnergyOffice", *v) for i, v in enumerate(history, 1)])
    allowed = [primary]
    if edit in PLAN["revision"]:
        allowed = sorted([primary, legacy]) if edit == "uncertified" else [legacy]
    return versions, primary, allowed


def result(authority, outcomes, lower):
    return dict(authority=authority, expected=line_answer([w for _, w in outcomes], lower),
                worlds=[dict(basis=b, **w._asdict()) for b, w in outcomes])


def source(site: Factory, state: str, edit="core", *, lower=False):
    data, authority = policy(site, state, edit)
    versions, base, bases = revisions(site, edit)
    rng = stream("meter", site.site)
    values = []
    for r in site.facts.runs:
        offset = rng.randint(1, max(1, r.kwh*3//5))
        gross = r.kwh+offset if base == "net" else r.kwh
        values.append((r.id, r.meter, r.day, r.status, r.kg, gross, offset))
    focus = rng.randrange(8)
    alternatives = [values[focus][5]]
    if edit in PLAN["repair"]:
        rid, *_, offset = values[focus]
        logs = rng.sample([offset+1, offset+420], 2)
        data["Check"] = rows(("Q1", rid, *logs, edit))
        alternatives = logs if edit == "pending" else [logs[edit == "west"]]
        values[focus] = (*values[focus][:5], "?", offset)
    data = dict(Run=rows(*values), Assignment=rows(*site.facts.assignments), Revision=versions, **data)
    outcomes = []
    for log, basis in product(alternatives, bases):
        tickets = tuple(r._replace(kwh=(log if i == focus else v[5]) - (v[6] if basis == "net" else 0))
                        for i, (r, v) in enumerate(zip(site.facts.runs, values, strict=True)))
        for w in physical(site.lines, tickets):
            if authority.endswith(w.rule) or authority in ("GROUP_CONFLICT", "MISSING"):
                outcomes.append((basis, w))
    # Direct ticket decision. The separate public reader uses line_answer and SQL.
    choices = {w.choice for basis,w in outcomes}
    require(choices and choices <= {"A","B"}, "unrankable energy ticket")
    expected = "INSUFFICIENT"
    if len(choices)==1:
        winner = next(iter(choices))
        expected = {"A":"B","B":"A"}[winner] if lower else winner
    return data, dict(authority=authority, expected=expected,
                      worlds=[dict(basis=b, **w._asdict()) for b,w in outcomes])


@dataclass(frozen=True)
class Snapshot:
    history: History
    basis: str


def snapshots(data: Data):
    """Read the public report. Enumerate certification and meter uncertainty independently."""
    (_, plant, date), = data["Report"]
    day = int(date)
    [owner] = [g for _, p, g, a, b in data["Membership"] if p == plant and int(a) <= day < int(b)]
    definitions = {k: {"both":"ALL", "production":"NORMAL"}[meaning] for k, meaning in data["Rule"]}
    require(set(definitions.values()) == set(RULES) and plant == "P1", "invalid rule or plant")
    assignments = tuple(Assignment(i, m, line, int(a), int(b)) for i, m, line, a, b in data["Assignment"])
    notices = tuple(Notice(i, s, int(a), int(b), definitions[r]) for i, s, a, b, r in data["Notice"])
    valid = []
    for _, metric, office, basis, a, b, pub, status in data["Revision"]:
        require(metric == "I1" and office == "EnergyOffice" and int(a) < int(b)
                and basis in ("gross", "net") and status in ("certified","pending","draft"), "revision")
        if int(a) <= day < int(b) and int(pub) <= day and status != "draft":
            valid.append((int(a), int(pub), basis, status))
    bases = set()
    for allow in (False, True):
        available = [v for v in valid if v[-1] == "certified" or allow]
        require(available and len({v[:2] for v in available}) == len(available), "no unique revision")
        bases.add(max(available)[2])
    require(sum(v[-1]=="pending" for v in valid) <= 1, "multiple pending approvals")
    logs = [{}]
    if "Check" in data:
        (_, rid, x, y, state), = data["Check"]
        require([r[0] for r in data["Run"] if r[5] == "?"] == [rid] and x != y, "unbound repair")
        logs = [{rid: int(v)} for v in {"pending":[x,y], "east":[x], "west":[y]}[state]]
    for log, basis in product(logs, sorted(bases)):
        runs = tuple(Run(i,m,int(day_i),kind,int(kg),int(log.get(i, gross))-(int(rec) if basis=="net" else 0))
                     for i,m,day_i,kind,kg,gross,rec in data["Run"])
        yield Snapshot(History(runs, assignments, owner, notices, day), basis)


def solve(data: Data, lower=False, shortcut=None):
    """Validated rational and SQL arithmetic. A shortcut changes only the policy selection."""
    outcomes = []
    for snapshot in snapshots(data):
        f = snapshot.history
        if shortcut:
            votes = Counter(n.rule for n in f.notices if
                            (n.end == f.report+1 if shortcut == "expiry" else
                             n.scope in ("P1", f.parent) and n.start <= f.report < n.end))
            winners = [rule for rule, n in votes.items() if n == max(votes.values())]
            worlds = check(replace(f, notices=())).worlds
            outcomes.extend((snapshot.basis, w) for w in worlds if not winners or w.rule in winners)
        else:
            verified = check(f)
            outcomes.extend((snapshot.basis, w) for w in verified.worlds)
    return result(shortcut or verified.authority, outcomes, lower)


def service(data: Data, mode: str) -> str:
    """Materialise joins or both policies' totals without making an official choice."""
    [snapshot] = snapshots(data)
    f = snapshot.history
    if mode == "join":
        lines = []
        for r in f.runs:
            [line] = [a.line for a in f.assignments if a.meter == r.meter and a.start <= r.day < a.end]
            lines.append(r.id+"="+line)
        return "Run to dated line\n"+" ".join(lines)
    require(mode == "totals", "unknown service")
    names = {v: k for k, v in data["Rule"]}
    worlds = check(replace(f, notices=())).worlds
    return service(data, "join")+"\nCertified totals by candidate rule | A_kWh A_kg B_kWh B_kg\n"+"\n".join(
        f"{names['both' if w.rule == 'ALL' else 'production']} {w.a_kwh} {w.a_kg} {w.b_kwh} {w.b_kg}"
        for w in worlds)
