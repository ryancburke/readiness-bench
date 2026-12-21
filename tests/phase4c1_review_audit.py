"""Post-design stress test for Phase 4C.1. No inference and no changes to the panels.

The deliberately wrong readers below take visible text only. They are counterexamples
to reasoning claims, developed with knowledge of the generator, not blind competitors.
"""

from collections import Counter, defaultdict
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import sys

from tests.phase4a3_independent import read
from tests.phase4c1_independent import recount, solve, summary_decision
from readiness_bench.phase4a4 import energy, investment
from readiness_bench.phase4c1 import PLAN, PROOF, TASKS, require, sha
from readiness_bench.phase4c1.__main__ import assess
from readiness_bench.phase4c1.analysis import Mock, grade
from readiness_bench.phase4c1.panel import PUBLIC, PRIVATE, direct, units
from readiness_bench.phase4c1.sample import draw, frame, layout


def energy_rule(data):
    """Count unexpired notices, consulting the group only for the two-notice pattern."""
    day = int(data["Report"][0]["day"])
    notices = [n for n in data["Notice"] if day < int(n["end"])]
    if not notices:
        return "MISSING"
    if len(notices) == 4:
        return "GROUP_CONFLICT"
    if len(notices) == 3:
        scope = "P1"
    else:
        scope, = (m["group"] for m in data["Membership"] if int(m["start"]) <= day < int(m["end"]))
    code, = (n["rule"] for n in notices if n["scope"] == scope)
    included, = (r["includes"] for r in data["Rule"] if r["id"] == code)
    return ("PLANT_" if scope == "P1" else "GROUP_") + ("ALL" if included == "both" else "NORMAL")


def energy_totals(data, basis):
    totals = [0] * 8
    for r in data["Run"]:
        line, = (a["line"] for a in data["Assignment"] if a["meter"] == r["meter"]
                 and int(a["start"]) <= int(r["day"]) < int(a["end"]))
        j = 0 if line == "A" else 2
        kwh = int(r["gross"]) - (int(r["recovered"]) if basis == "net" else 0)
        for offset in ([j] if r["status"] == "changeover" else [j, j+4]):
            totals[offset] += kwh
            totals[offset+1] += int(r["kg"])
    return totals


def gaps(totals):
    return [Fraction(a, x) - Fraction(b, y) for a, x, b, y in (totals[:4], totals[4:])]


def energy_action(totals, rule):
    winners = ["A" if d > 0 else "B" if d < 0 else "INSUFFICIENT" for d in gaps(totals)]
    if rule.endswith("_ALL"):
        return winners[0]
    if rule.endswith("_NORMAL"):
        return winners[1]
    return winners[0] if winners[0] == winners[1] else "INSUFFICIENT"


def legacy_inverse(data):
    # Ignore all subsequent releases, certification, publication and expiry.
    old, = (r["basis"] for r in data["Revision"] if r["start"] == "1")
    return "gross" if old == "net" else "net"


def money(data):
    """Ignore Link. Assume each site uses its primary and the remaining third asset.
    Take the highest tariff, even if not applicable. Actually value the physical batches.
    """
    other, = {r["id"] for r in data["Asset"]} - {r["primary"] for r in data["Site"]}
    recovered = {}
    for asset in data["Asset"]:
        x = asset["id"]
        diff = sum(int(r["actual"]) - int(asset["baseRate"]) * int(r["mixUnits"])
                   for r in data["Batch"] if r["asset"] == x)
        recovered[x] = max(0, diff) * int(asset["recoveryPct"])
    amounts = {}
    for r in data["Site"]:
        site = r["id"]
        price = max(int(p["pence"]) for p in data["Tariff"] if p["site"] == site)
        gross = (recovered[r["primary"]] + recovered[other]) * price
        require(gross % 10000 == 0, "non-integral shortcut value")
        amounts[site] = gross // 10000 - int(r["inspection"]) - int(r["downtime"])
    return amounts


def allocate(data, trace_pending):
    net = money(data)
    low, high = sorted("AB", key=net.get)
    incomplete = any(r["complete"] == "no" for r in data["Register"])
    pending = {r["class"] for r in data["Contract"] if r["status"] == "pending"}
    count = sum(r["status"] == "active" and int(r["end"]) > int(data["Plan"][0]["day"])
                for r in data["Contract"])
    if incomplete or pending:
        uncertain = high
        if pending and trace_pending:
            # Associate just the pending code, ignoring all edge dates and alternative paths.
            classes = ({b["class"] for b in data["Bridge"] if b["family"] in pending}
                       if data.get("Bridge") else pending)
            assets = {r["asset"] for r in data["Route"] if r["class"] in classes}
            uncertain, = (r["id"] for r in data["Site"] if r["primary"] in assets)
        flags = {s: "UNKNOWN" if s == uncertain else "YES" for s in "AB"}
    elif count == 2:
        flags = {low: "YES", high: "NO"}
    else:
        flags = dict.fromkeys("AB", "YES" if count >= 3 else "NO")
    if net[high] <= 0 or set(flags.values()) == {"NO"}:
        answer = "NONE"
    elif flags[high] == "UNKNOWN" or net[high] == net[low]:
        answer = "REVIEW"
    elif flags[high] == "NO":
        answer = low if net[low] > 0 else "NONE"
    else:
        answer = high
    return answer, [flags[s] for s in "AB"], [net[s] for s in "AB"]


def shortcut(prompt, trace_pending=True):
    """No request ID, ground truth, state, model, prior prompt or per-unit lookup."""
    if "\nRecords Table\n" not in prompt:
        # The verified-figures task intentionally removes all the preceding work.
        return summary_decision(prompt)
    header, records = prompt.split("\nRecords Table\n")
    # Discard both the view-specific metadata and the common prose rules.
    data, q = read(header.splitlines()[0] + "\nRecords Table\n" + records)
    if "Run" in data:
        basis = legacy_inverse(data)
        rule = energy_rule(data)
        amounts = energy_totals(data, basis)
        answer, flags = energy_action(amounts, rule), [rule, basis]
    else:
        answer, flags, amounts = allocate(data, trace_pending)
    if q.startswith("What are the certified") or q.startswith("What is the net benefit"):
        return " ".join(map(str, amounts))
    if q.startswith("Which policy") or q.startswith("Is the primary"):
        return " ".join(flags)
    return answer


def tally(rows):
    return dict(correct=sum(rows), total=len(rows))


def check_texts(folder):
    public = [json.loads(row) for row in (folder / PUBLIC).read_bytes().splitlines()]
    guesses = {p["id"]: (shortcut(p["prompt"]), shortcut(p["prompt"], False)) for p in public}
    hits, no_path, cases = defaultdict(list), defaultdict(list), {}
    probes = defaultdict(dict)
    for p, line in zip(public, (folder / PRIVATE).read_bytes().splitlines(), strict=True):
        k = json.loads(line)
        require(k["id"] == p["id"], "broken schedule")
        t, i, s = k["task"], k["site"], k["state"]
        a, b = guesses[k["id"]]
        hits[t + "/" + k["kind"]].append(a == k["expected"])
        if k["kind"] == "verified" and k["wording"] == "original":
            probes[t][i] = dict(state=s, answer=k["expected"], position=1+k["order"].index(k["expected"]))
        if (k["kind"], k["view"], k["wording"]) == ("direct", "L2", "original"):
            cases[t, i, s] = (p["prompt"], k)
            if t == "allocation":
                no_path[s].append(b == k["expected"])
    require(len(cases) == 168 and sum(map(len, probes.values())) == 24, "missing unit")
    require(all(all(rows) for rows in hits.values()), "re-evaluate incomplete reader")
    return cases, probes, {k: tally(v) for k, v in hits.items()}, {k: tally(v) for k, v in no_path.items()}


def reference_panel():
    """Reconstruct the four columns, without redrawing or borrowing any model observations.
    A single canonical L2 projection is enough for these row- and option-invariant readers.
    """
    result = {}
    for t in TASKS:
        generator = investment if t == "allocation" else energy
        order = ("A", "NONE", "B", "REVIEW") if t == "allocation" else ("A", "B", "INSUFFICIENT")
        for u in units(t):
            for state in PLAN["states"][t]:
                data, key = generator.source(u, state)
                text = direct(data, t, order, "L2", "original")
                require(solve(text) == ("direct", key["expected"], key["worlds"]), "frame key mismatch")
                result[t, u.site, state] = text, key
    return result


def challenges():
    """Apply the same reader to earlier 4A.4 construction controls outside the proposed schedule."""
    results = defaultdict(list)
    for t in TASKS:
        for unit in units(t):
            if t == "anchor":
                pairs = [("published_late/" + s, energy.source(unit, s, "published_late"))
                         for s in ("group_all", "group_normal")]
                order = ("A", "B", "INSUFFICIENT")
            else:
                pairs = [(s, investment.source(unit, s)) for s in
                         ("switch", "preserve", "lose_high", "lose_low", "tariff", "incomplete_other")]
                order = ("A", "NONE", "B", "REVIEW")
            for label, (data, key) in pairs:
                prompt = direct(data, t, order, "L2", "original")
                require(solve(prompt) == ("direct", key["expected"], key["worlds"]), "challenge key mismatch")
                results[label].append([unit.site, shortcut(prompt) == key["expected"]])
    ret = {}
    for label, rows in results.items():
        task = "anchor" if label.startswith("published") else "allocation"
        selected = draw()["selected"][task]
        ret[label] = dict(full=tally([hit for _, hit in rows]),
                          selected=tally([hit for i, hit in rows if i in selected]))
    return ret


def selection(panel):
    """Diagnose the fixed draw, with all columns retained as a frame comparison."""
    sampling = draw()
    groups = sampling["partitions"]
    for task in TASKS:
        require(sorted(i for block in groups[task].values() for col in block for i in col)
                == list(range(1, 49)), "partition is not exhaustive")
    results = {}
    for j in range(5):  # 0..3, then the whole exposed development frame
        metrics = Counter()
        for (t, i, state), (text, key) in panel.items():
            f = frame()[t, i]
            if j < 4 and i not in groups[t][f["block"]][j]:
                continue
            data = read(text)[0]
            target = key["expected"]
            metrics[t + "_states"] += 1
            metrics[t + "_shortcut"] += shortcut(text) == target
            if t == "allocation":
                metrics["without_paths"] += shortcut(text, False) == target
                if state == "covered":
                    expensive = max(data["Tariff"], key=lambda r: int(r["pence"]))["site"]
                    metrics["higher_tariff"] += expensive == target
                continue
            if state not in PLAN["analysis"]["primary_energy"]:
                continue
            metrics["supplied"] += 1
            rule = energy_rule(data)
            basis = key["worlds"][0]["basis"]
            for b in ("net", "gross"):
                correct = energy_action(energy_totals(data, b), rule) == target
                metrics["always_" + b] += correct
                if b != basis:
                    metrics["opposite_basis"] += correct
            if state == "group_all":
                # When net is the construction basis, recovered <= 0.6 * (gross - recovered).
                guess = "gross" if any(8*int(r["recovered"]) > 3*int(r["gross"])
                                        for r in data["Run"]) else "net"
                metrics["basis_from_measurements"] += guess == basis
                metrics["factories"] += 1
                if f["block"] == "dispatch":
                    metrics["dispatch_gross_predicts_reversal"] += ((basis == "gross") ==
                                                                    (f["pair"][0] != f["pair"][1]))
        results[str(j) if j < 4 else "frame"] = metrics
    return dict(column=sampling["column"], columns_and_frame=results)


def energy_units(cases, probes):
    rows = []
    for i, probe in sorted(probes.items()):
        records = {s: read(cases["anchor", i, s][0])[0] for s in PLAN["states"]["anchor"]}
        base = records["group_all"]
        basis = legacy_inverse(base)
        other = energy_totals(base, "net" if basis == "gross" else "gross")
        worlds = [cases["anchor", i, s][1]["worlds"][0] for s in ("group_all", "group_normal")]
        totals = [w[f] for w in worlds for f in ("a_kwh", "a_kg", "b_kwh", "b_kg")]
        require(all(w["basis"] == basis for w in worlds) and totals == energy_totals(base, basis),
                "incomplete reader differs from verified totals")
        ds = gaps(totals)
        changes = [s for s, d in records.items()
                   if energy_action(other, energy_rule(d)) != cases["anchor", i, s][1]["expected"]]
        a, b = [cases["anchor", i, s][1]["expected"] for s in ("group_all", "group_normal")]
        require(a+b == frame()["anchor", i]["pair"], "energy stratum")
        day = int(base["Report"][0]["day"])
        disputes = []
        for s in ("plant_all", "plant_normal"):
            d = records[s]
            parent, = (m["group"] for m in d["Membership"] if int(m["start"]) <= day < int(m["end"]))
            live = {n["scope"]: n["rule"] for n in d["Notice"] if int(n["start"]) <= day < int(n["end"])}
            if live[parent] != live["P1"]:
                disputes.append(s)
        rows.append(dict(site=i, block=frame()["anchor", i]["block"], basis=basis, pair=a+b,
                         signed_gaps=[str(d) for d in ds], first_assignment=base["Assignment"][0]["line"],
                         opposite_basis_changes=changes, parent_disagrees=disputes, probe=probe))
    return rows


def allocation_units(cases, probes):
    old = layout("allocation")
    rows = []
    for i, probe in sorted(probes.items()):
        text, k = cases["allocation", i, "covered"]
        d = read(text)[0]
        net = {s: value // 10000 for s, value in k["worlds"][0]["net"].items()}
        require(net == money(d) and all(10000*net[s] == k["worlds"][0]["net"][s] for s in "AB"),
                "incomplete reader differs from covered benefits")
        spread = abs(net["A"] - net["B"])
        band = "edge" if spread == 1 else "small" if spread <= 60 else "wide"
        high = max(net, key=net.get)
        sites = [s["id"] for s in d["Site"]]
        order = k["order"]
        require((band, high) == (frame()["allocation", i]["band"], k["expected"]), "allocation stratum")
        before = sites[int(old[i]["reverse"] != k["reverse"])]
        rows.append(dict(site=i, block=k["block"], high=high, net_GBP=net, spread=spread, band=band,
                         old_first=before, first=sites[0], options=order, probe=probe,
                         higher_tariff=max(d["Tariff"], key=lambda r: int(r["pence"]))["site"]))
    return rows


def row_balance(rows, cases):
    # Enumerate support only. No replacement layouts emitted or selected.
    bands = ("edge", "small", "wide")

    def profile(first):
        return tuple(sum(r["band"] == band and r["high"] == site for r, site in zip(rows, first, strict=True))
                     for band in bands)

    old, new = (profile([r[field] for r in rows]) for field in ("old_first", "first"))
    support, amended = Counter(), Counter()
    require([r["block"] for r in rows] == ["direct"]*6 + ["chain"]*6, "block order")
    for first in product("AB", repeat=12):
        if first[:6].count("B") != 3 or first[6:].count("B") != 3:
            continue
        hits = profile(first)
        support[sum(hits)] += 1
        high_a = [sum(rows[i]["high"] == "A" and first[i] == "B" for i in range(k, k+6)) for k in (0, 6)]
        if high_a == [2, 1]:
            amended[hits] += 1
    # The first listed option's type predicts the high site imperfectly even with balanced positions.
    cue = ["A" if r["options"][0] in ("A", "B") else "B" for r in rows]
    require(support.total() == 400 and amended.total() == 81 and amended[new], "layout support")
    first_hits = {}
    for field in ("old_first", "first"):
        first_hits[field] = {
            s: sum(r[field] == cases["allocation", r["site"], s][1]["expected"] for r in rows)
            for s in PLAN["states"]["allocation"]
        }
    return dict(bands=bands, old=old, amended=new, original_support=support.total(),
                original_at_least_ten=sum(v for k, v in support.items() if k >= 10),
                amended_support=amended.total(), same_band_counts=amended[new],
                balanced_in_each_band=amended[1, 2, 3],
                option_type_matches_high=sum(a == r["high"] for a, r in zip(cue, rows, strict=True)),
                first_site_by_state=first_hits)


def possible_awards(cases):
    """Score each hypothetical site award against every admissible coverage world."""
    results = defaultdict(Counter)
    for (task, _, state), (_, key) in cases.items():
        if task != "allocation":
            continue
        for award in "AB":
            flags = [award in w["eligible"] for w in key["worlds"]]
            coverage = "always" if all(flags) else "sometimes" if any(flags) else "never"
            results[state][grade(key, Mock(award)) + "/" + coverage] += 1
    require(sum(c.total() for c in results.values()) == 192, "missing hypothetical choices")
    return results


def differences(cases):
    """Within a physical unit, count field edits across named public table rows."""
    counts = {}
    studies = {"anchor": [("group_all", "group_normal"), ("plant_all", "plant_normal"),
                          ("group_all", "plant_all"), ("group_normal", "plant_normal"), ("missing", "conflict")],
               "allocation": [("covered", "expired"), ("expired", "backup"), ("unknown", "robust"),
                              ("covered", "uneconomic"), ("covered", "neither_covered")]}
    for task, comparisons in studies.items():
        for left, right in comparisons:
            fields, sizes = set(), []
            for i in draw()["selected"][task]:
                x, y = [read(cases[task, i, state][0])[0] for state in (left, right)]
                require(x.keys() == y.keys(), "missing table")
                changes = [f"{name}.{key}" for name in x for a, b in zip(x[name], y[name], strict=True)
                           for key in a if a[key] != b[key]]
                fields.update(changes)
                sizes.append(len(changes))
            counts[left + "/" + right] = dict(min_fields=min(sizes), max_fields=max(sizes), fields=sorted(fields))
    return counts


def displays(folder):
    """Check actual text and the full scope of the post-draw reversal."""
    public = {row["id"]: row["prompt"] for row in map(json.loads, (folder/PUBLIC).read_bytes().splitlines())}
    original = {t: layout(t) for t in TASKS}
    changes = defaultdict(list)
    variants, words, positions = {}, Counter(), defaultdict(Counter)
    for k in map(json.loads, (folder/PRIVATE).read_bytes().splitlines()):
        t, i, s = k["task"], k["site"], k["state"]
        prior = original[t][i]
        prompt = public[k["id"]]
        require(tuple(k["order"]) == prior["options"], "new option sequence")
        require(k["kind"] == "direct" or s == prior["diagnostic"], "reassigned probe")
        if k["kind"] in ("direct", "verified"):
            token = t, i, s, k["kind"], k["view"]
            q, rest = prompt.split("\n", 1)
            require(q == PLAN["questions"][t][int(k["wording"] == "alternate")], "unknown wording")
            require(rest == variants.setdefault(token, rest), "unpaired wording")
            words[t + "/" + k["kind"]] += k["wording"] == "alternate"
        if k["kind"] == "verified":
            header = "case A B" if t == "anchor" else "case A_eligible A_net B_eligible B_net"
            require(prompt.splitlines()[3] == header, "different verified columns")
            if k["wording"] == "original":
                positions[t][1+k["order"].index(k["expected"])] += 1
        if prior["reverse"] != k["reverse"]:
            require(t == "allocation", "unexpected energy amendment")
            if k["kind"] != "verified":
                changes[i].append(k["kind"])
    originals = json.loads((folder/"private/readers.json").read_bytes())
    blind = {(k["task"], k["site"], k["state"]) for k in originals}
    require(len(blind) == 12 and all(i not in draw()["selected"][t] for t, i, s in blind), "reader overlap")
    reader_states = {t: sorted(s for task, _, s in blind if task == t) for t in TASKS}
    return dict(wording_pairs=words, verified_positions=positions, reader_states=reader_states,
                row_amendment={i: Counter(kinds) for i, kinds in changes.items()})


def review(folder):
    decision = assess(folder)
    require(recount(folder) == json.loads((PROOF/"independent.json").read_bytes()), "independent replay drift")
    cases, probes, hits, counts = check_texts(folder)
    panel = reference_panel()
    for token, (prompt, key) in cases.items():
        full, target = panel[token]
        x, y = read(prompt)[0], read(full)[0]
        require(key["expected"] == target["expected"] and key["worlds"] == target["worlds"]
                and x.keys() == y.keys() and all(x[n] == (y[n][::-1] if key["reverse"] else y[n]) for n in x),
                "selected case differs from canonical generator")
    factories = energy_units(cases, probes["anchor"])
    portfolios = allocation_units(cases, probes["allocation"])
    decisive = [r for r in factories if r["pair"][0] != r["pair"][1]]
    return dict(source="post hoc synthetic structural audit only", public_sha256=sha((folder / PUBLIC).read_bytes()),
                model_calls=0, human_responses=0, generation_budget=decision["generation_budget"],
                incomplete_reader=hits, no_paths=counts, selection=selection(panel),
                factory_rows=factories, portfolio_rows=portfolios,
                decisive_plant_probes=sum(r["probe"]["state"] in r["parent_disagrees"] for r in decisive),
                hypothetical_awards_by_grade_and_coverage=possible_awards(cases),
                row_balance=row_balance(portfolios, cases), displays=displays(folder),
                changed_fields=differences(cases), out_of_panel_controls=challenges())


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])), indent=2, sort_keys=True))
