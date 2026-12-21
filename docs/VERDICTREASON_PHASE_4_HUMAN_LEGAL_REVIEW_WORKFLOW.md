# VerdictReason — Phase 4 Qualified Human Legal Review Workflow

**Workflow Engine:** `backend/src/bsa_workspace.py` + `backend/src/bsa_review.py` (offline-only, SHA-256 hash-chained `audit_trail`)
**Workspace:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`

---

## 1. Reviewer Record Requirements
Every review submission must capture:
- Reviewer full name, professional qualification (e.g., Bar Council enrolment / LL.M.), legal expertise, organization/affiliation, and reviewer authorization status.
- `entry_id`, `chunk_id`, `source_document_id`, `source_page`, review decision, reasoning/comments, verifiable `evidence_references`, ISO `review_date`, and `reviewer_sign_off=True` (Boolean) for `human_verified`.

## 2. Permitted Outcomes & Fail-Closed Rules
- **Outcomes:** `APPROVED` (`human_verified`), `REJECTED` (`rejected`), `NEEDS_CORRECTION` (`discrepancy_found`), `NEEDS_ADDITIONAL_EVIDENCE` (`awaiting_legal_confirmation`), `DISAGREEMENT_ESCALATED`.
- **Fail-Closed Guarantees:** Incomplete, placeholder, or future-dated records are rejected by `HumanReviewRecord`; `BSA-DISC-001` blocks `BSA_CL_143` until resolved; disagreements append to `audit_trail` without overwriting prior history.

## 3. Step-by-Step Reviewer Instructions
1. Inspect the entry via `python -m src.bsa_workspace --view BSA_CL_<N>` (or prioritized order from `prioritize_entries_by_citation_frequency()`).
2. Compare `chunk_text` against the authenticated India Code / eGazette PDF at the recorded `source_page_references`.
3. Verify post-`2025-10-06` amendment/corrigendum status.
4. Record the validated decision and sign-off via `record_workspace_decision()`, then verify `verify_audit_trail()`.
