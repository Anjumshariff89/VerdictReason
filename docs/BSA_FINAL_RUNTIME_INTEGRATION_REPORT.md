# VerdictReason — Phase 5: Runtime Integration Report

- **Statutory Resolver (`backend/src/statutory_resolver/`):** `mappings.v1.json` has `0` populated entries (`synthetic_mappings.v1.json` is kept strictly separate for tests). Unverified or missing mappings fail safely without fabricating equivalences.
- **Fail-Closed Runtime Gate (`backend/src/evidence_critic/critic.py` & `backend/app.py`):**
  - `is_passage_verified()` requires `verification_status == "human_verified"`, strict Boolean `reviewer_sign_off is True`, and zero unresolved discrepancies (`BSA-DISC-001` or any non-empty `discrepancy_id`).
  - `filter_verified_statutory_results()` is enforced on `POST /api/retrieve`, `POST /api/analyze` (single-query, multi-query `execute_query_plan`, and corrective retry), and `evaluate_coverage()`.
  - `judicial_decision` retrieval remains unaffected.
- **Offline Workspace Gate (`backend/src/bsa_workspace.py`):** `lookup_verified_bsa_section()` enforces `verify_audit_trail()`, `HumanReviewRecord`, `review_status == "human_verified"`, `reviewer_sign_off is True`, and zero unresolved discrepancies.
