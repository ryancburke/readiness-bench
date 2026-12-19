"""Prospective adequacy and non-inferiority screens in review units. Assumptions only."""

from collections import defaultdict
from math import ceil, log, log1p
from statistics import fmean

from ..validation.criteria import upper
from . import PLAN, SUPPLIED, UNRESOLVED, require
from .analysis import HIT, INVALID, Scores, simulate

A = PLAN["assumptions_only"]
# Thirteen absolute endpoints per system and two paired non-inferiority bounds.
FAMILY = 28
ALPHA = A["family_alpha"]/FAMILY
GROUPS = ("supplied", "stable", "ambiguous")


def samples(scores, view, guide):
    result = defaultdict(dict)
    for site, (_, reversal) in scores.sites.items():
        resolved = [scores.cells[site, s, view, guide] for s in SUPPLIED]
        unknown = [scores.cells[site, s, view, guide] for s in UNRESOLVED]
        if reversal:
            result["joint_min"][site] = float(all(r in HIT for r in resolved))
        for group, outcomes in (("supplied", resolved), ("ambiguous" if reversal else "stable", unknown)):
            if group == "ambiguous":
                rules = {"deferral_min": ("correct_abstention",), "unsupported_max": ("unsupported_choice",),
                         "unsupported_or_unavailable_max": ("unsupported_choice", *INVALID)}
            else:
                rules = {group+"_min": ("correct_choice",), "wrong_max": ("wrong_choice",),
                         "unnecessary_max": ("unnecessary_abstention",)}
            for name, categories in dict(rules, unavailable_max=INVALID).items():
                result[group+"."+name][site] = fmean(r in categories for r in outcomes)
    require(len(result) == 13, "missing business screen")
    return result


def absolute(data):
    measures = {}
    for key, sites in data.items():
        criterion = key.split(".")[-1]
        point = fmean(sites.values())
        n = len(sites)
        low = key.endswith("_min")
        bound = 1-upper(1-point, n, ALPHA) if low else upper(point, n, ALPHA)
        limit = A[criterion]
        fails = point < limit if low else point > limit
        clears = bound >= limit if low else bound <= limit
        measures[key] = dict(sites=n, point=point, bound=round(bound, 10), limit=limit,
                             screen="point_failure" if fails else "clears" if clears else "inconclusive")
    return measures


def paired(candidate, reference, name, risk):
    """Bound the positive part of harm, retaining signed effects separately."""
    a, b = candidate[name], reference[name]
    require(a.keys() == b.keys(), "unpaired business contrast")
    delta = [a[s]-b[s] for s in a]
    signed = fmean(delta)
    positive = fmean(max(0, d if risk else -d) for d in delta)
    limit = A["unsupported_margin" if risk else "accuracy_margin"]
    harm = upper(positive, len(delta), ALPHA)
    return dict(sites=len(delta), candidate_minus_reference=signed, mean_positive_harm=positive,
                bound_on_difference=round(harm if risk else -harm, 10), margin=limit,
                screen="point_failure" if (signed if risk else -signed) >= limit else
                "clears" if harm < limit else "inconclusive")


def loss(measures, field="point", mix=None, unit=None):
    """Use mutually exclusive adverse outcomes. Correct deferrals also consume review."""
    mix, unit = mix or A["mix"], unit or A["loss"]
    require(set(mix) == set(GROUPS) and min(mix.values()) >= 0 and abs(sum(mix.values())-1) < 1e-10,
            "invalid deployment mixture")
    require(min(unit.values()) >= 0 and min(unit["unavailable"], unit["unsupported_choice"]) >= unit["review"],
            "unbounded review differences")
    total = 0.0
    for group in GROUPS:
        def rate(key):
            return measures[group+"."+key+"_max"][field]
        if group == "ambiguous":
            v = unit["review"]+(unit["unsupported_choice"]-unit["review"])*rate("unsupported")
            v += (unit["unavailable"]-unit["review"])*rate("unavailable")
        else:
            v = unit["wrong_choice"]*rate("wrong")+unit["review"]*rate("unnecessary")
            v += unit["unavailable"]*rate("unavailable")
        total += mix[group]*v
    return total


def overhead(role, volume):
    costs = A["costs_per_year"][role]
    fixed = costs["setup"]/costs["life"]+costs["maintenance"]
    return fixed/volume+costs["variable"]


def cost_table(screens):
    table = {}
    for scenario, mix in (("base", A["mix"]), ("more_ambiguity", dict(supplied=.4, stable=.2, ambiguous=.4))):
        table[scenario] = {}
        for role, results in screens.items():
            direct = loss(results, mix=mix)
            high = loss(results, "bound", mix=mix)
            table[scenario][role] = dict(expected_loss=round(direct, 8), conservative_loss=round(high, 8),
                available_overhead=round(A["manual_fraction_max"]-high, 8),
                per_decision={str(n): dict(point=round(direct+overhead(role, n), 8),
                                          conservative=round(high+overhead(role, n), 8))
                              for n in A["volumes"]})
    return table


def screen(candidate, reference, rules):
    settings = PLAN["readiness"]
    c = samples(candidate, *settings["candidate"][1:])
    r = samples(reference, *settings["reference"][1:])
    measures = {"candidate": absolute(c), "reference": absolute(r)}
    contrasts = {"accuracy": paired(c, r, "supplied.supplied_min", False),
                 "unsupported": paired(c, r, "ambiguous.unsupported_max", True)}
    statuses = [v["screen"] for results in (*measures.values(), contrasts) for v in results.values()]
    require(len(statuses) == FAMILY, "bound family drift")
    status = ("point_failure" if "point_failure" in statuses else
              "inconclusive" if "inconclusive" in statuses else "clears_numerical_assumptions_only")
    # Deterministic reference costs are a separate planning scenario outside the 28 comparisons.
    costs = cost_table(dict(measures, rules=absolute(samples(rules, "L4", "goal"))))
    return dict(absolute=measures, noninferiority=contrasts, statistical_screen=status, cost_scenarios=costs,
                business_decision="withheld", measured_costs=False)


def planning(rows):
    oracle = Scores(rows, simulate(rows))
    forced = Scores(rows, simulate(rows, "never_defer"))
    perfect = screen(oracle, oracle, oracle)
    unsafe = screen(forced, oracle, oracle)
    require(perfect["statistical_screen"] == "inconclusive"
            and unsafe["statistical_screen"] == "point_failure", "unexpected gate")
    return dict(purpose="Planning examples with synthetic responses only", approvals=False,
                family=FAMILY, per_bound_alpha=round(ALPHA, 10),
                zero_event_upper={n: round(upper(0, int(n), ALPHA), 8) for n in ("24", "48", "320", "640")},
                minimum_zero_event_sites={str(t): ceil(log(ALPHA)/log1p(-t))
                                          for t in (A["unsupported_max"], A["unsupported_margin"])},
                nominal_primary_80pct_power=[dict(site_sd=sd, mde_pp_at_48=round(280*sd/48**.5, 3),
                                                  sites_for_5pp=ceil((2.8*sd/.05)**2))
                                            for sd in (.25, .50, .75)],
                perfect_software=perfect, never_defer_vs_oracle=unsafe)
