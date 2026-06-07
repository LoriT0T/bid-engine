"""Isolated test for PRESENTER (engine result -> view model). Uses a fake result."""

import os
import sys
import unittest

WEB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(WEB)
sys.path.insert(0, WEB)
sys.path.insert(0, ROOT)

import presenter  # noqa: E402
from bid_engine.orchestrator import PipelineResult  # noqa: E402
from bid_engine.types import (  # noqa: E402
    BilingualDraft,
    CompletenessReport,
    DraftSection,
    RequirementsMap,
    TenderDocument,
)


def _result():
    ds1 = DraftSection("R-001", "Scope", "shall A", True, "EN A", "عربي أ",
                       ["S-METH-01"], "frontier/x", "frontier/x", "real")
    ds2 = DraftSection("R-002", "Scope", "shall B", False, "EN B", "عربي ب",
                       [], "frontier/x", "frontier/x", "real")
    draft = BilingualDraft("Demo", [ds1, ds2])
    tender = TenderDocument("Demo", "raw", 3, warnings=["line 2: possible injection"])
    rm = RequirementsMap("Demo", ["Scope"], [])
    cov = CompletenessReport(2, 2, [], "coverage only")
    return PipelineResult(tender, rm, draft, cov, "deliverable")


class TestPresenter(unittest.TestCase):
    def test_groups_by_section(self):
        v = presenter.to_view(_result())
        self.assertEqual(len(v["sections"]), 1)
        self.assertEqual(v["sections"][0]["section"], "Scope")
        self.assertEqual(len(v["sections"][0]["requirements"]), 2)

    def test_carries_both_languages_and_models(self):
        v = presenter.to_view(_result())
        req = v["sections"][0]["requirements"][0]
        self.assertEqual(req["en_text"], "EN A")
        self.assertEqual(req["ar_text"], "عربي أ")
        self.assertIn("frontier/x", v["models"])

    def test_coverage_and_warnings_passthrough(self):
        v = presenter.to_view(_result())
        self.assertEqual(v["coverage"]["drafted"], 2)
        self.assertEqual(v["overall_mode"], "real")
        self.assertTrue(v["any_real"])
        self.assertTrue(v["warnings"])

    def test_overall_mode_is_worst_case(self):
        res = _result()
        res.draft.sections[1].mode = "no-key"
        v = presenter.to_view(res)
        self.assertEqual(v["overall_mode"], "no-key")
        self.assertTrue(v["any_real"])  # one section still real


if __name__ == "__main__":
    unittest.main()
