"""Small blinded human review packet with a copyable, empty answer sheet."""

from itertools import product
from pathlib import Path

from ..artifacts import jsonl, write_new
from ..prompts import render
from ..reference import POLICIES
from ..validity.totals import totals_prompt
from .sampling import ARMS, STRATA, stream, swap
from .schedule import Observation, identity


def write_packet(root: Path, observations: list[Observation]) -> None:
    rng = stream("review")
    pool = list(observations)
    rng.shuffle(pool)
    selected, used = [], set()

    def take(predicate):
        for t in pool:
            unit = t.case.seed, t.case.arm, t.case.number
            if unit not in used and predicate(t):
                used.add(unit)
                selected.append(t)
                return
        raise ValueError("review packet lacks a requested example")

    # Reserve uncommon shortcut ties first. No official ties are admissible.
    for name in ("energy/abstain", "lowest-production/abstain", "energy-digits", "production-digits"):
        take(lambda t: t.key.supplied and t.actions[name] == "INSUFFICIENT")
    for arm, group, supplied in product(ARMS, STRATA, (False, True)):
        take(lambda t: t.case.arm == arm and t.case.group == group and t.key.supplied == supplied)
    rng.shuffle(selected)

    prompts, sheet = [], []
    for i, t in enumerate(selected):
        k, site = t.key, t.case.site
        rows = t.case.orders()[k.order]
        if k.swapped:
            rows = swap(rows)
        visible = site.policy if k.supplied else None
        text = totals_prompt(render(rows, ("coded", "descriptive")[i % 2], visible, bool(i % 4 < 2)))
        rid = identity(text)
        prompts.append({"id": rid, "prompt": text})
        rules = (visible,) if visible else POLICIES
        blank = {p: {label: {"kg": None, "kwh": None} for label in "AB"} for p in rules}
        sheet.append({"id": rid, "response": {"action": "", "totals": blank}})

    folder = root / "review"
    folder.mkdir()
    write_new(folder / "prompts.jsonl", jsonl(prompts))
    write_new(folder / "blank.jsonl", jsonl(sheet))
    pages = [f"## {n}. `{p['id']}`\n\n```text\n{p['prompt']}\n```\n"
             for n, p in enumerate(prompts, 1)]
    write_new(folder / "worksheet.md", ("# Blinded numerical review\n\n"
              "Work independently using only this worksheet. Fill a copy of blank.jsonl. "
              "Retain each ID, enter the numerical totals and choose the action.\n\n"
              + "\n".join(pages)).encode("utf-8"))
