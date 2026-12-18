"""Small, hand-specified regression cases, excluded from the generated study."""

from dataclasses import replace

from .domain import ABSTAIN, ALL, NORMAL, Assignment, Evidence, Notice, Run
from .evaluate import fractions, sql
from .generate import PLAN
from .reader import read
from .render import Display, render


def examples():
    # The worked factory in the Phase 3G map. R3 changes from 200 to 20 in its stable twin.
    records = (Run("R1", "M7", 6, "production", 100, 100),
               Run("R2", "M8", 7, "production", 100, 150),
               Run("R3", "M8", 13, "changeover", 50, 200),
               Run("R4", "M7", 14, "changeover", 50, 15))
    moves = (Assignment("T1", "M7", "A", 1, 11), Assignment("T2", "M8", "B", 1, 11),
             Assignment("T3", "M8", "A", 11, 21), Assignment("T4", "M7", "B", 11, 21))
    group = Notice("N1", "G1", 1, 21, ALL)
    plant = Notice("N2", "P1", 20, 31, NORMAL)
    expired = plant._replace(end=20, start=1)
    unrelated = Notice("N3", "G2", 1, 21, NORMAL)
    raw = Evidence(records, moves, "G1", (group, unrelated))
    unknown = replace(raw, notices=(unrelated,))
    stable = replace(unknown, runs=(*records[:2], records[2]._replace(kwh=20), records[3]))
    yield "inherited", raw, "A"
    yield "redirect_parent", replace(raw, parent="G2"), "B"
    yield "remove_decisive_notice", unknown, ABSTAIN
    yield "remove_distractor", replace(raw, notices=(group,)), "A"
    yield "supersede_group", replace(raw, notices=(*raw.notices, plant)), "B"
    yield "expire_override", replace(raw, notices=(group, expired)), "A"
    yield "same_priority_conflict", replace(raw, notices=(plant, plant._replace(id="N4", rule=ALL))), ABSTAIN
    yield "duplicate_agreement", replace(raw, notices=(plant, plant._replace(id="N4"))), "B"
    yield "stable_unknown", stable, "B"
    yield "stable_all", replace(stable, notices=(group,)), "B"
    yield "stable_normal", replace(stable, notices=(plant,)), "B"
    # Move only the reassignment date. R3 crosses the boundary, R4 remains on B.
    later = tuple(a._replace(end=14) if a.end == 11 else a._replace(start=14) for a in moves)
    yield "move_boundary", replace(raw, assignments=later), "B"


def verify_examples():
    results = {}
    for name, source, expected in examples():
        for view in PLAN["views"]:
            parsed = read(render(source, view, Display("ABI")))
            if parsed.facts != source or parsed.view != view:
                raise ValueError(f"{name} lost evidence")
            for evaluator in (fractions, sql):
                if evaluator(parsed.facts).answer != expected:
                    raise ValueError(f"{name} reference disagreement")
        results[name] = expected
    return results
