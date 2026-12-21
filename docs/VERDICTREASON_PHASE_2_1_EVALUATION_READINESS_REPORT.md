# VerdictReason — Phase 2.1 Classification & Evaluation Readiness Report

**Date:** 2026-12-20
**Implementation Readiness:** `READY_FOR_HUMAN_ANNOTATION_AND_LIVE_EVAL`
**Measured Live Retrieval Quality:** `NOT_MEASURED`
**Overall Production Status:** `NOT_PRODUCTION_READY`

---

## 1. Query Classification Refinement (`backend/src/evidence_critic/critic.py`)
- **Gap Addressed:** `StatutoryResolver` currently returns `normalized_ids=[]` for standalone `65B` queries (`mappings.v1.json` is unpopulated), so `classify_query_intent_mode()` previously classified `"Explain Section 65B electronic record certificate requirements"` as `"pure_judicial"`.
- **Change Applied:** Added `_EXPLICIT_65B_RE` (`\b(?:section\s+65\s*-?\s*b|65\s*-?\s*b)\b`) to `classify_query_intent_mode()` (`backend/src/evidence_critic/critic.py:166-183`).
  - Explicit `65B` / `BSA` / `IEA` / `Evidence Act` queries without judicial/case-law terms (`courts`, `judgments`, `orders`, `bail`, `cases`) now classify as `"pure_statutory"` and abstain fail-closed when no verified statutory text exists.
  - Explicit `65B` / `BSA` / `IEA` / `Evidence Act` queries that also ask for judicial/bail reasoning classify as `"mixed"`.
  - Pure judicial bail queries (including `"Bail in cases involving digital evidence"` without explicit statute references) remain `"pure_judicial"`.
- **Regression Coverage (`backend/tests/test_phase2_rag_and_eval.py`):**
  - Added `test_phase2_1_65b_and_electronic_record_classification` covering `pure_statutory` `65B` abstention, `mixed` `65B` + bail with `Statutory Limitation:` notice, and `pure_judicial` digital-evidence bail.
  - Added `test_phase2_1_mixed_query_with_verified_judicial_and_verified_statutory` covering the positive mixed branch where both verified judicial and verified statutory passages are present (no limitation notice).

## 2. Versioned Evaluation Dataset (`backend/eval/eval_queries.v2.jsonl`)
- Created `backend/eval/eval_queries.v2.jsonl` (`10` queries across `pure_judicial`, `pure_statutory`, and `mixed` intents) with required schema fields:
  - `query_id`, `query`, `query_intent`, `expected_case_ids`, `expected_citations`, `expected_abstention`, `statutory_verification_required`, `human_annotation_status`
- **No fabricated ground truth:** `expected_case_ids` and `expected_citations` are `[]`, and all `10` entries carry `human_annotation_status: "PENDING_HUMAN_ANNOTATION"`.

## 3. Live Evaluation Readiness
- **Credential Configuration Check (values not exposed):**
  - `SUPABASE_URL`: configured (`True`)
  - `SUPABASE_SERVICE_ROLE_KEY`: configured (`True`)
  - `GEMINI_API_KEY`: configured (`True`)
- **Missing Dependencies / Blockers for Live Measurement:**
  1. **Outbound Network / DNS Isolation in Sandbox:** Live `retrieve_judgments()` connectivity check failed with `httpcore.ConnectError: [Errno 11001] getaddrinfo failed`.
  2. **Human Ground-Truth Annotation:** All `10` entries in `backend/eval/eval_queries.v2.jsonl` are `PENDING_HUMAN_ANNOTATION` (`expected_case_ids = []`, `expected_citations = []`).
- **Live Metrics Status (Mock Results NOT Substituted):**
  - Citation recall (live): `NOT_MEASURED`
  - Retrieval relevance (live): `NOT_MEASURED`
  - Abstention precision (live): `NOT_MEASURED`
  - Faithfulness (live): `NOT_MEASURED`
  - p50 / p95 latency (live): `NOT_MEASURED`

## 4. Verification & Safeguards
- **Focused Classification, Security & Golden Gate Tests:** `43 passed in 7.12s` (`test_phase2_rag_and_eval.py`, `test_golden_gates.py`, `test_phase1_security_and_sync.py`, `test_bsa_runtime_gate.py`, `test_security_hardening.py`).
- **Full Backend Pytest Suite:** **`174 passed in 23.64s`** (`0` failed, `0` skipped, exit code `0`).
- **Git Diff Check:** `git diff --check` exited `0`.
- **Protected SHA-256 Hashes (`MATCH`, unchanged):**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3`
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3`
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4`
- **Production Status:** Remains `NOT_PRODUCTION_READY`.
