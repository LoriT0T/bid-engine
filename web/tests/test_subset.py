"""Isolated tests for SUBSET (Quick-demo selection). No network, no engine call."""

import os
import sys
import unittest

WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, WEB)
sys.path.insert(0, os.path.dirname(WEB))

import subset  # noqa: E402
from bid_engine.types import Requirement  # noqa: E402


def _reqs():
    return [
        Requirement("R-001", "Scope", "The Consultant shall conduct a diagnostic.", True, ["diagnostic"]),
        Requirement("R-002", "Scope", "The bidder shall propose a roadmap.", True, ["roadmap"]),
        Requirement("R-004", "Scope", "يجب على الاستشاري إعداد دراسة.", True, ["دراسة"]),
        Requirement("R-010", "Methodology", "The Consultant shall describe QA.", True, ["qa"]),
        Requirement("R-016", "Commercial Proposal", "The bidder shall submit a fixed-fee proposal.", True, ["fee"]),
        Requirement("R-018", "Compliance", "The Consultant shall comply with regulations.", True, ["comply"]),
    ]


class TestSubset(unittest.TestCase):
    def test_returns_target_count(self):
        out = subset.select_subset(_reqs(), target=4)
        self.assertEqual(len(out), 4)

    def test_covers_english_arabic_commercial_compliance(self):
        out = subset.select_subset(_reqs(), target=4)
        sections = {r.section for r in out}
        # an Arabic-source requirement is present
        self.assertTrue(any(subset._has_arabic(r.text) for r in out))
        # commercial and compliance are represented
        self.assertIn("Commercial Proposal", sections)
        self.assertIn("Compliance", sections)

    def test_preserves_tender_order(self):
        out = subset.select_subset(_reqs(), target=4)
        ids = [r.id for r in out]
        self.assertEqual(ids, sorted(ids))  # R-00x ordering is monotonic in tender order

    def test_small_input_returned_whole(self):
        small = _reqs()[:3]
        self.assertEqual(len(subset.select_subset(small, target=4)), 3)

    def test_deterministic(self):
        a = [r.id for r in subset.select_subset(_reqs())]
        b = [r.id for r in subset.select_subset(_reqs())]
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
