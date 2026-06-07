"""End-to-end wiring test for the ORCHESTRATOR, using a FakeSeam (no network).

Proves the whole chain composes on a real-shaped tender without any model call.
"""

import unittest

from bid_engine.orchestrator import run_pipeline
from tests.fakes import FakeSeam

TENDER = """RFP — Advisory
2. Scope
The Consultant shall conduct a current-state diagnostic.
يجب على الاستشاري إعداد دراسة للوضع الراهن.
3. Team
Key personnel must be fluent in Arabic and English.
"""


class TestOrchestrator(unittest.TestCase):
    def test_full_pipeline_end_to_end(self):
        seam = FakeSeam()
        result = run_pipeline(TENDER, seam)
        self.assertGreaterEqual(len(result.requirements.requirements), 3)
        self.assertEqual(len(result.draft.sections), len(result.requirements.requirements))
        self.assertEqual(result.completeness.missing_requirement_ids, [])
        self.assertIn("SYNTHETIC", result.deliverable_markdown)
        # every requirement produced both languages
        for s in result.draft.sections:
            self.assertTrue(s.en_text and s.ar_text)

    def test_pipeline_runs_in_no_key_like_mode(self):
        # FakeSeam with no-key mode should still produce a full deliverable
        result = run_pipeline(TENDER, FakeSeam(mode="no-key"))
        self.assertTrue(result.deliverable_markdown)
        self.assertEqual(
            result.completeness.drafted_requirements,
            result.completeness.total_requirements,
        )


if __name__ == "__main__":
    unittest.main()
