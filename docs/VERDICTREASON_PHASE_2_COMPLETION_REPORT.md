# VerdictReason — Phase 2 Completion Report

**Phase Status:** `PHASE_2_COMPLETE`
**Production Readiness:** `NOT_PRODUCTION_READY` (external legal review, official statutory currency confirmation, `BSA-DISC-001` adjudication, `mappings.v1.json` approval, and `statutory_corpus_chunks` deployment remain open)

## 1. Summary of Completed Objectives
1. **Judicial Bail Retrieval vs. Statutory BSA Abstention Separation (`backend/src/evidence_critic/critic.py`, `backend/app.py`):**
   - Added `classify_query_intent_mode(query, statutory_resolver_result)` returning `"pure_judicial"`, `"pure_statutory"`, or `"mixed"`.
   - `pure_judicial` bail queries succeed using verified `judicial_decision` passages without requiring BSA statutory results.
   - `pure_statutory` queries abstain cleanly in `POST /api/analyze` when no verified statutory result (`has_stat_support`) is available.
   - `mixed` queries allow grounded judicial reasoning while attaching a deterministic `statutory_notice` explaining that BSA statutory authority is pending verification.
2. **Untrusted-Judgment Prompt-Injection Hardening (`backend/src/generator.py`):**
   - Hardened `SYSTEM_PROMPT` to treat retrieved judgment passages strictly as untrusted data.
   - Added `_escape_attr()` and `_sanitize_untrusted_text()` to neutralize fake closing tags (`</retrieved_judgment>`) and injected `<system>` / `<developer>` / `<instructions>` tags.
   - Wrapped every retrieved chunk in `<retrieved_judgment index="..." case_id="..." chunk_id="...">...</retrieved_judgment>` with escaped attributes and separated trusted instructions in `build_user_prompt()`.
3. **Planner Metadata Filter Allowlist Validation (`backend/src/retriever.py`, `backend/src/query_planner/planner.py`, `backend/app.py`):**
   - Defined `ALLOWED_FILTER_FIELDS`, `ALLOWED_FILTER_OPERATORS`, `FilterValidationError`, and `validate_metadata_filters(filters)` in `backend/src/retriever.py`.
   - Wired `validate_metadata_filters()` into `merge_filters()`, `retrieve_judgments()`, and `plan_queries()`.
   - Wired `FilterValidationError` to HTTP `400` in both `POST /api/retrieve` and `POST /api/analyze`.
   - Updated `backend/tests/test_query_planner.py::test_supported_and_unsupported_metadata_filters` to assert strict rejection (`FilterValidationError`) for unsupported fields (`year`, `ipc_sections`, `unknown_col`).
4. **Expanded Ablation Evaluation (`backend/eval/metrics.py`, `backend/eval/run_ablation.py`):**
   - Added `compute_one_retry_uplift`, `compute_abstention_precision`, `compute_citation_recall` (validating against `allowed_citations` including retrieved `case_id`s and `case_title`s), and `compute_latency_percentiles` (returning `"N/A (mock mode)"` in mock mode for deterministic checkpoint comparison).
   - Extended `run_ablation.py` to capture per-query timing, initial vs. retry top-k case IDs, and `allowed_citations`.
5. **Regression Tests & Verification (`backend/tests/test_phase2_rag_and_eval.py`):**
   - Added dedicated Phase 2 regression tests covering query intent separation, prompt-injection neutralization, metadata filter allowlist / SQLi rejection, and ablation metrics.

## 2. Verification Summary
- **Backend Test Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`172 passed, 0 failed, 0 skipped`**
- **Mock Ablation Harness:** `eval/run_ablation.py --mock` -> `[MOCK] Completed 13/13 queries. System A guardrail=0.0%, System B guardrail=100.0%`
- **Protected Hashes:** `backend/src/bsa_review.py` (`c243409f719a38ba39f00a0a11e49d750cb48364f7a00a0152a1bb8fff3f98a3`) and all 6 protected BSA governance/corpus files remain byte-for-byte unchanged.
- **Whitespace / Diff Check:** `git diff --check` exited `0`.
