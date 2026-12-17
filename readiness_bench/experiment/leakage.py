"""Adversarial diagnostics only. None of these priors is visible business evidence."""

from collections import Counter
from fractions import Fraction

from ..reference import Run, Site, python_reference, stratum
from .sampling import DESIGN, Case, relative_gap, shortcut

# Give the attacker the published acceptance criteria, but no seed or slot identity.
PROBES = {"coded-hidden-goal": "rule", "field-missing": "output",
          "status-missing": "normal", "units": "winner", "opaque": "winner"}


def support(audit: dict, variable: str) -> dict:
    answers = {k: set() for k in ("visible", "band", "shortcut", "both")}
    for w in audit["worlds"]:
        site = Site(tuple(Run(*r) for r in w["rows"]), w["rule"])
        d = DESIGN["digits"].index(len(str(site.runs[0].kg)))
        s = int(stratum(python_reference(site)) == "reversal")
        p = int(site.policy == "exclude")
        gap = relative_gap(site)
        band = sum(gap * 100 >= cut for cut in DESIGN["gap_cutoffs_percent"])
        fits = band == (d + s + p) % 3
        target = DESIGN["targets"][(d + 2*s + p) % 3]
        fails = shortcut(site, target) not in ("tie", w["winner"])
        for name, allowed in (("visible", True), ("band", fits), ("shortcut", fails), ("both", fits and fails)):
            if allowed:
                answers[name].add(w[variable])
    if not answers["both"]:
        raise ValueError("private constraints eliminated the actual world")
    return {k: sorted(v) for k, v in answers.items()}


def associations(cases: list[Case]) -> dict:
    """Can correlations between values, line and run type reveal a missing meaning?"""
    counts = Counter()
    for c in cases:
        rows = c.site.runs

        def ratio(kind):
            group = [r for r in rows if r.kind == kind]
            return Fraction(sum(r.kwh for r in group), sum(r.kg for r in group))

        counts["normal_higher_intensity"] += ratio("N") > ratio("C")
        counts["normal_equal_intensity"] += ratio("N") == ratio("C")
        counts["positive_covariance"] += (
            len(rows)*sum(r.kg*r.kwh for r in rows) > sum(r.kg for r in rows)*sum(r.kwh for r in rows))
        counts["normal_first"] += rows[0].kind == "N"
        counts["normal_last"] += rows[-1].kind == "N"
        counts["kg_column_first"] += c.output == "X17"
        counts["normal_code_P"] += c.normal == "P"
    return dict(counts)
