"""Verify the post-design audit separately from the unchanged qualification tests."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from readiness_bench.phase4c1a import REPO
from readiness_bench.phase4c1a.__main__ import assess
from readiness_bench.phase4c1a.panel import PUBLIC
from tests.phase4c1a_review_audit import reduced, review


def redact(text, table, columns):
    """Make accidental use of the excluded fields conspicuous."""
    header, rest = text.split("\n" + table + " | ")
    names, *rows = rest.splitlines()
    indices = [names.split().index(c) for c in columns]
    for pos, row in enumerate(rows):
        if " | " in row:
            break
        fields = row.split()
        for i in indices:
            fields[i] = "MASKED"
        rows[pos] = " ".join(fields)
    return header + "\n" + table + " | " + "\n".join([names, *rows])


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name) / "panel"
        cls.decision = assess(cls.root, create=True)
        cls.result = review(cls.root)

    def test_receipt_preserves_hold(self):
        self.assertEqual(self.result, json.loads((REPO / "docs/phase4c1a-review.json").read_bytes()))
        self.assertEqual(self.decision["control_checks"], self.result["locked_control_checks"])
        self.assertEqual(self.decision["generation_budget"], 0)
        self.assertEqual(self.result["installation"]["all_three_pairs_correct_by_unit"],
                         {"holder": 0, "archived": 0})

    def test_discarded_fields_do_not_reach_restricted_readers(self):
        for row in (self.root / PUBLIC).read_bytes().splitlines():
            text = json.loads(row)["prompt"]
            if "\nRecords Table\n" not in text:
                continue
            for omit in (False, True):
                if "\nRevision | " in text:
                    fields = ["status", "end"] + (["published"] if omit else [])
                    masked = redact(text, "Revision", fields)
                else:
                    fields = ["asset"] + (["site", "start", "end"] if omit else [])
                    masked = redact(text, "Link", fields)
                self.assertEqual(reduced(text, omit=omit), reduced(masked, omit=omit))

    def test_scope_arithmetic(self):
        cost = self.result["planning"]
        counts = cost["calls_by_group"]
        self.assertEqual(sum(counts.values()), self.decision["planned_if_both_approved"])
        self.assertEqual(counts["order"], 4*(288+144))
        # Per factory, four new direct states and six pairs of component questions.
        self.assertEqual(counts["certification"], 4*12*(4*4 + 6*2*2))
        # Per portfolio, four new direct states, five amount states and covered eligibility.
        self.assertEqual(counts["installation"], 4*12*(4*4 + 5*2 + 2))
        self.assertEqual(cost["scopes"]["focused_proposal"]["calls"], sum(counts.values()) - counts["other"])
