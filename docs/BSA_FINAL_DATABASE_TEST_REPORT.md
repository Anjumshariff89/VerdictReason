# VerdictReason — Phase 5: Database & Mapping Test Report

- **Live Supabase Migration / DB Tests:** `NOT RUN` (Live Supabase migrations are prohibited until legal review, currency verification, and operator authorization are complete).
- **Automated Offline Schema, Mapping, Resolver & Runtime-Gate Tests (Verified in Full Suite):**
  - `backend/tests/test_bsa_corpus.py`: offline ingestion dry-run, chunking, and source-aware critic tests.
  - `backend/tests/test_bsa_runtime_gate.py`: `172` pending entries blocked, `BSA-DISC-001` & other discrepancy IDs blocked, missing/non-bool `reviewer_sign_off` rejected, `/api/retrieve` & `/api/analyze` fail-closed tests.
  - `backend/tests/test_statutory_resolver.py`: resolver schema, empty `mappings.v1.json`, and synthetic mapping tests.
