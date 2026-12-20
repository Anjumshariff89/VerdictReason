# VerdictReason — `BSA-DISC-001` Regression Test Report

- **Runtime Gate Enforcement (`backend/src/evidence_critic/critic.py` & `backend/src/bsa_workspace.py`):**
  - `is_passage_verified()` rejects any statutory passage with unresolved `BSA-DISC-001` (`resolved is not True`) or any other non-empty unresolved `discrepancy_id`.
  - `lookup_verified_bsa_section("143")` returns `status="blocked_unverified"` (`verified=False`, `chunks=[]`).
- **Regression Tests Covering `BSA-DISC-001`:**
  - `backend/tests/test_bsa_runtime_gate.py`: `test_all_172_pending_review_entries_and_bsa_disc_001_blocked_by_lookup`, `test_passage_gate_rejects_unverified_and_bsa_disc_001_statutory_passages`, `test_api_retrieve_and_analyze_drop_unverified_bsa_while_preserving_judicial`.
  - `backend/tests/test_bsa_workspace.py`: `test_section_143_blocked_until_bsa_disc_001_resolved_and_supports_correction_or_rejection`.
  - `backend/tests/test_bsa_review.py`: `test_immutability_resolved_discrepancy_lock_and_signoff_workflow_safety`.
