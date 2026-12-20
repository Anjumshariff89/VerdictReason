# Phase 3C.6 — BSA Legal Review Execution Guide

- **Governance Engine:** `backend/src/bsa_review.py` (`validate_review_record()`, `transition_review_status()`, `resolve_discrepancy()`)
- **Workspace:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` (`172` entries, `184` chunks)

## Evidence-Backed Decision Handling
| Condition | Required `bsa_review.py` Status | Required Fields |
| :--- | :--- | :--- |
| No reviewer evidence supplied | `pending_review` | Default state; `reviewer_sign_off=False` |
| Review started, incomplete | `in_review` | `reviewer_identity_or_role`, `review_date` |
| Legal / textual issue found | `discrepancy_found` or `rejected` | Non-empty `DiscrepancyRecord` (or `rejected` rationale) |
| Insufficient source certainty / clarification | `awaiting_legal_confirmation` | Outstanding question / discrepancy reference |
| Genuine completed legal approval | `human_verified` | Role/identity (no unnecessary PII), ISO `review_date`, `verification_evidence`, `reviewer_sign_off=True`, zero unresolved discrepancies |
