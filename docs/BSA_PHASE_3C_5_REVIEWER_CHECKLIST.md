# Phase 3C.5 — Qualified Legal Reviewer Execution Checklist

1. **Confirm Post-`2025-10-06` Currency:** Verify India Code & eGazette for any amendment or corrigendum affecting the section.
2. **Enter Review (`Not yet reviewed` → `Under review`):** Call `transition_review_status(rec, "in_review", reviewer_identity_or_role=..., review_date=...)`.
3. **Compare Provision & Chunks:** Check all mapped `chunk_ids` against the official PDF/Gazette text (subsections, provisos, explanations, illustrations, and Schedule Parts A & B).
4. **Handle Section 143 (`BSA-DISC-001`):** Confirm Section 143(2) `'examination-in-chief'` and resolve `BSA-DISC-001` via `resolve_discrepancy()` before approving Section 143.
5. **Log New Discrepancies Separately:** Use `DiscrepancyRecord` (`Requires clarification` / `Blocked by source uncertainty`); never edit chunk text directly.
6. **Final Sign-Off (`Verified by qualified reviewer`):** Transition to `human_verified` only with non-empty `reviewer_identity_or_role`, valid `review_date`, non-empty `verification_evidence`, `reviewer_sign_off=True`, and zero unresolved discrepancies.
