"""Keep physical tickets. Project policy and version records independently of the public reader."""

from functools import lru_cache

from ..phase4a2.generate import Factory
from ..phase4a3 import anchor
from ..phase4a3.evidence import Data, rows
from . import PLAN, PREVIOUS, require, stream


@lru_cache(maxsize=1)
def layouts():
    """Each winner stratum has three gross and three net factories. Block all three frequencies."""
    layout = {}
    sites = list(anchor.factories())
    for start in range(0, 48, 6):
        for basis in ("gross", "net"):
            group = [s for s in sites[start:start+6] if anchor.revisions(s, "core")[1] == basis]
            size = 3 if (start//6 + int(basis == "net")) % 2 else 5
            designs = [(size, size//2), (4, 2), (size, size//2 + 1)]
            stream("frequency", start, basis).shuffle(designs)
            for s, design in zip(group, designs, strict=True):
                layout[s.site] = design
    return layout


def revisions(site: Factory, edit: str):
    """Inactive history can repeat either definition. Publication changes only one date."""
    rng = stream("versions", site.site)
    day = site.facts.report
    _, current, _ = anchor.revisions(site, "core")
    fallback = "net" if current == "gross" else "gross"
    size, repeats = layouts()[site.site]
    start = day - rng.randint(4, 8)
    published = start + rng.randint(0, 3)
    end = day + rng.randint(2, 9)
    winner = (current, day+1 if edit == "future_start" else start,
              day if edit == "expired_revision" else end,
              day+1 if edit == "published_late" else published,
              {"draft": "draft", "uncertified": "pending"}.get(edit, "certified"))
    history = [(fallback, 1, day+8, 1, "certified"), winner]
    bases = [current]*(repeats-1) + [fallback]*(size-repeats-1)
    rng.shuffle(bases)
    for i, basis in enumerate(bases):
        # Distinct later drafts, future or as-yet-unpublished releases.
        effect = day - i - 1
        history.append(rng.choice([(basis, effect, day+10, day+2, "certified"),
                                   (basis, effect, day+10, day-1, "draft"),
                                   (basis, day+2+i, day+10, day-1, "certified")]))
    rng.shuffle(history)
    return rows(*[(f"V{i}", "I1", "EnergyOffice", *v) for i, v in enumerate(history, 1)])


def override(site: Factory, state: str, edit: str) -> Data:
    """Hold identities, dates, membership and lapsed notices fixed across the full 2 x 2 x 2."""
    day = site.facts.report
    base, _ = anchor.policy(site, "plant_all", "core")
    [parent] = [g for _, _, g, lo, hi in base["Membership"] if int(lo) <= day < int(hi)]
    other = "G2" if parent == "G1" else "G1"
    codes = {meaning: code for code, meaning in base["Rule"]}
    values = (codes["both"], codes["production"])
    # All four backgrounds appear six times within each block, three per reversal status.
    index = (site.site-1) % 24
    j, k = divmod(index, 6)
    background = (k + (2 if j in (2, 3) else 0)) % 4
    labels = {"P1": values[state == "plant_normal"],
              parent: values[(background // 2) ^ (edit in ("parent", "both_groups"))],
              other: values[(background % 2) ^ (edit in ("unrelated", "both_groups"))]}
    new = []
    for ident, scope, start, end, rule in base["Notice"]:
        if int(start) <= day < int(end):
            rule = labels[scope]
            if scope == parent and edit == "absent":
                end = day
            if scope == other and edit == "irrelevant":
                end = day + (1 if int(end) != day + 1 else 7)
        elif scope == parent and edit in ("duplicate", "dispute"):
            rule = labels[parent] if edit == "duplicate" else next(v for v in values if v != labels[parent])
            end = day + 3
        new.append((ident, scope, start, end, rule))
    return dict(base, Notice=rows(*new))


def source(site: Factory, state: str, edit="core"):
    require(state in PLAN["anchor"], "bad anchor state")
    plant = state.startswith("plant")
    allowed = (PLAN["priority"] + PLAN["plant_cross"] if plant else
               PREVIOUS["revision"] + PREVIOUS["repair"] if state.startswith("group") else [])
    require(edit == "core" or edit in allowed, "bad energy edit")
    # Independent ticket worlds are functions of physical measurements, release and rule.
    # Neither the rewritten revision table nor any generated notice enters this calculation.
    data, truth = anchor.source(site, state, "core" if plant else edit)
    if plant:
        data.update(override(site, state, edit))
    data["Revision"] = revisions(site, edit)
    return data, truth
