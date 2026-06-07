"""Isolated test for COMPLETENESS (reserved coverage seam)."""

import unittest

from bid_engine.completeness import check
from bid_engine.types import (
    BilingualDraft,
    DraftSection,
    Requirement,
    RequirementsMap,
)


def _ds(rid):
    return DraftSection(requirement_id=rid, section="S", requirement_text="t",
                        mandatory=False, en_text="e", ar_text="a",
                        source_snippet_ids=[], en_model="m", ar_model="m", mode="real")


def _req(rid):
    return Requirement(id=rid, section="S", text="t", mandatory=False, keywords=[])


class TestCompleteness(unittest.TestCase):
    def test_full_coverage(self):
        rm = RequirementsMap("T", ["S"], [_req("R-001"), _req("R-002")])
        draft = BilingualDraft("T", [_ds("R-001"), _ds("R-002")])
        rep = check(rm, draft)
        self.assertEqual(rep.total_requirements, 2)
        self.assertEqual(rep.drafted_requirements, 2)
        self.assertEqual(rep.missing_requirement_ids, [])

    def test_detects_missing(self):
        rm = RequirementsMap("T", ["S"], [_req("R-001"), _req("R-002")])
        draft = BilingualDraft("T", [_ds("R-001")])
        rep = check(rm, draft)
        self.assertEqual(rep.drafted_requirements, 1)
        self.assertEqual(rep.missing_requirement_ids, ["R-002"])


if __name__ == "__main__":
    unittest.main()
