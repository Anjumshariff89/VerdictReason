# VerdictReason Phase 3C.9 — Validator Test Report

- **BSA-Specific Test Suite (`4` files, `30` tests):**
  `Set-Location backend; ..\.venv\Scripts\pytest.exe tests/test_bsa_review.py tests/test_bsa_audit.py tests/test_bsa_corpus.py tests/test_bsa_evidence_intelligence.py -v`
  - **Result:** **`30 passed` in 0.81s** (`0` failed, `0` skipped)
- **New Phase 3C.9 Regression Tests in `backend/tests/test_bsa_review.py` (`3` tests added; `14` total in file):**
  1. `test_future_dates_and_placeholders_rejected`
  2. `test_missing_mandatory_fields_and_incorrect_types_rejected`
  3. `test_review_packet_template_direct_model_compatibility`
- **Protected-File & Corpus Integrity Confirmed:**
  - `a2023-47.pdf`: `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
  - `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400ba0eb929700b8d85a0397ecb3f39926c5a53b9dcbbc384291a9744cd0a9` (`184` `pending_review`)
  - `mappings.v1.json`: `1fb13e4c24c047c81c51d2fa62cacf7b201127de7679916fe33aba1c3b5146d9`
  - `172/172` entries `pending_review`, `sign_off: false`; `BSA-DISC-001` unresolved (`awaiting_legal_confirmation`).
