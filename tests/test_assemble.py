"""Isolated test for ASSEMBLE. Deterministic markdown compilation."""

import unittest

from bid_engine.assemble import assemble
from bid_engine.types import (
    BilingualDraft,
    CompletenessReport,
    DraftSection,
    TenderDocument,
)


def _fixtures():
    tender = TenderDocument(title="Demo Tender", raw_text="x", char_count=1, warnings=[])
    ds = DraftSection(requirement_id="R-001", section="Methodology",
                      requirement_text="shall describe methodology", mandatory=True,
                      en_text="EN answer.", ar_text="إجابة عربية.",
                      source_snippet_ids=["S-METH-01"],
                      en_model="frontier/x", ar_model="arabic/jais", mode="real")
    draft = BilingualDraft(tender_title="Demo Tender", sections=[ds])
    report = CompletenessReport(total_requirements=1, drafted_requirements=1,
                                missing_requirement_ids=[], note="coverage only")
    return tender, draft, report


class TestAssemble(unittest.TestCase):
    def test_contains_both_languages_and_models(self):
        tender, draft, report = _fixtures()
        md = assemble(tender, draft, report, "1× real")
        self.assertIn("EN answer.", md)
        self.assertIn("إجابة عربية.", md)
        self.assertIn("arabic/jais", md)

    def test_rtl_wrapping_for_arabic(self):
        tender, draft, report = _fixtures()
        md = assemble(tender, draft, report, "1× real")
        self.assertIn('dir="rtl"', md)

    def test_synthetic_disclaimer_present(self):
        tender, draft, report = _fixtures()
        md = assemble(tender, draft, report, "1× real")
        self.assertIn("SYNTHETIC", md)

    def test_mandatory_flagged(self):
        tender, draft, report = _fixtures()
        md = assemble(tender, draft, report, "1× real")
        self.assertIn("(mandatory)", md)

    def test_completeness_seam_rendered(self):
        tender, draft, report = _fixtures()
        md = assemble(tender, draft, report, "1× real")
        self.assertIn("Completeness check", md)


if __name__ == "__main__":
    unittest.main()
