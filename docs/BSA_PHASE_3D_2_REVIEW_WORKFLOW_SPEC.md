# VerdictReason Phase 3D.2 — Review Workflow Specification

1. **No Direct Approval:** `pending_review -> human_verified` is blocked; reviewers must transition `pending_review -> in_review` first.
2. **Mandatory Approval Evidence:** `human_verified` strictly requires non-placeholder `reviewer_identity_or_role`, non-future `review_date` (`YYYY-MM-DD`), `verification_evidence` (`>= 5` chars, non-placeholder), `reviewer_sign_off=True` (strict bool), and zero unresolved discrepancies.
3. **Section 143(2) Gate:** Approving Section `143` is blocked until `BSA-DISC-001` is resolved via `adjudicate_section_143_discrepancy()` (`bsa_review.resolve_discrepancy()`).
4. **Audit Trail:** Every `record_entry_decision()` and `adjudicate_section_143_discrepancy()` call appends a timestamped record (`action`, `previous_status`, `new_status`, `actor`/`reviewer_identity_or_role`, `date`, `evidence_reference`, `sign_off`) without mutating baseline files.
