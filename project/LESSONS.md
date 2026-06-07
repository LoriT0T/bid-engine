# LESSONS — bid-engine

Durable rules graduated from mistakes via the Foundry V0 MISTAKE_ENGINE. Each is
ENFORCED only once its guardrail is live.

---

**L-001 · Status: ENFORCED** · First seen 2026-06-07 · Recurrences: 0

- **INSTANCE:** A requirement that wrapped across two physical lines in the tender
  ("...the Ministry's key / services within the first eight weeks...") was extracted
  truncated at the line break; the continuation line, having no modal verb, was dropped.
- **CLASS:** Any requirement (or sentence) that spans more than one physical line is
  mis-segmented by line-by-line processing.
- **INVARIANT:** Text extraction segments on **logical units (paragraphs/sentences),
  not physical line-wraps.** Consecutive non-heading, non-blank lines are joined into
  one paragraph before sentence-splitting.
- **OWNING UNIT:** `bid_engine/extract.py` (paragraph buffer + `flush()`).
- **GUARDRAIL:** `tests/test_extract.py::test_wrapped_requirement_not_truncated` — a
  regression test asserting a two-line requirement is mined whole, with no `\n` and the
  tail clause present. Re-run on every change to extraction.
