"""Versioned token and scoring checks on the full schedule, including the inherited pairs."""

from ..phase4a1 import budget
from ..phase4a1.diagnostics import require
from ..phase4a1b import analysis as previous
from .config import PLAN, PROOF, ROOT
from .panel import KINDS

STRUCTURAL = previous.EXTRA + KINDS
screen = previous.screen  # The eight-state baseline is intentionally unchanged.


def tokens(root, receipt=PROOF/"receipts.json"):
    result = budget.report(root, receipt, pins=ROOT, extras=STRUCTURAL)
    require((result["context"], result["reserve"]) == (PLAN["context"], PLAN["reserve"]),
            "token contract mismatch")
    return result


def score(panel, links, data: bytes):
    return previous.score(panel, links, data, structural=STRUCTURAL)
