# BSA Final Legal Review Instructions

**Date:** `2026-12-21`
**Target Reviewers:** Qualified Indian Legal Reviewers (Advocates / Legal Researchers)

1. Confirm post-`2025-10-06` statutory currency against authenticated India Code (`https://www.indiacode.nic.in/handle/123456789/21494`) and eGazette (`https://egazette.gov.in/`) PDFs.
2. Inspect each entry in `docs/BSA_FINAL_LEGAL_REVIEW_TRACKER.csv` and `backend/data/processed/bsa_phase4/preliminary_review_batches.json` using `python -m src.bsa_workspace --view <entry_id>`.
3. Verify section numbers, headings, subsections, provisos, explanations, schedules, punctuation, page anchors, and source SHA-256 (`554b2b4a...116d5`).
4. Record decisions using `record_workspace_decision()` (`bsa_workspace.py`) without modifying protected source files.
5. Adjudicate `BSA-DISC-001` (Section `143(2)`) separately via `adjudicate_section_143_discrepancy()`.
