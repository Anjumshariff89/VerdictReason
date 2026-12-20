# VerdictReason — Phase 17: Legal Evidence Intake Guide

1. **Submission Format:** Completed `BSA_PHASE_13_REVIEWER_SIGNOFF_TEMPLATE.md` JSON payload per entry (or batch) recorded via `backend/src/bsa_workspace.py`.
2. **Validation Enforced:** `HumanReviewRecord` (`backend/src/bsa_review.py`) rejects placeholder identities, placeholder evidence (`< 5` chars), future dates, and non-Boolean `reviewer_sign_off`.
3. **Discrepancy Gate:** `BSA_CL_143` (`BSA-DISC-001`) cannot be submitted as `human_verified` until `adjudicate_section_143_discrepancy()` resolves `BSA-DISC-001`.
4. **Audit Integrity:** `save_workspace_session()` appends SHA-256 hash-chained events to `audit_trail`.
