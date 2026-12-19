"""V2 compilation and replay. No unpinned panel may be inspected or scored."""

from collections import Counter, defaultdict
from pathlib import Path

from .. import panel
from ..diagnostics import require
from .cases import design, items, validate_links
from .generate import PLAN, ROOT, VIEWS, decode, sites

PROOF = panel.PROOF / "v2"


def coverage(links):
    counts = defaultdict(Counter)
    for link in links:
        counts[link["task"], link["kind"], link["view"], link["guidance"]][link["changes"]] += 1
    for view in VIEWS:
        for guidance in PLAN["guidance"]:
            for kind, n in {"meter_ids": 768, "start_sole": 64, "start_opposing": 64,
                            "start_duplicate": 64, "start_local": 96, "report_day": 96,
                            "transfer": 192, "reinterpret": 192}.items():
                action = counts["action", kind, view, guidance]
                require(sum(action.values()) == n, f"missing {kind} controls")
                if kind in ("meter_ids", "transfer"):
                    require(min(action[True], action[False]) >= 48, f"weak {kind} control")
                else:
                    require(action[True] == (0 if kind == "start_duplicate" else n//2),
                            f"unexpected {kind} sensitivity")
                if kind.startswith("start_") or kind == "report_day":
                    authority = counts["authority", kind, view, "goal"]
                    require(authority == {kind != "start_duplicate": n}, f"wrong {kind} authority")
        for task in ("metric", "threshold"):
            require(sum(counts[task, "meter_ids", view, "goal"].values()) == 384,
                    "incomplete meter diagnostic")


def build():
    return panel.assemble(sites(), PLAN, design, items, validate_links, decoder=decode,
                          additional_source=lambda s: dict(exchanged_lines=s.exchanged, delay=s.delay,
                                                           profile=s.profile, report=s.base.report),
                          audit_links=coverage)


def verify(root: Path, *, create=False):
    return panel.verify(root, create=create, builder=build, pins=ROOT)


def load(root: Path):
    return panel.load(root, pins=ROOT)
