# VerdictReason — Phase 2 Independent Validation Audit

**Audit Date:** 2026-12-20
**Auditor Role:** Independent Senior RAG Security Auditor, Legal Retrieval QA Engineer, Evaluation Engineer

---

## Executive Verdict

- **Phase 2 Implementation Status:** `PASS` (with minor coverage gaps noted below)
- **Security Validation Status:** `PASS` (prompt-boundary hardening, strict metadata filter allowlist, and fail-closed statutory gates verified; residual LLM prompt-injection limitations documented)
- **Retrieval Evaluation Status:** `PARTIAL` / `NOT_MEASURED` for live retrieval & generation (mock harness metrics and formulas verified; real Supabase retrieval, real Gemini generation, labelled `expected_citations` recall, and live p50/p95 latencies are `NOT_MEASURED`)
- **Overall Production Status:** `NOT_PRODUCTION_READY` (external legal review of `172` BSA entries / `184` chunks, post-`2025-10-06` statutory currency confirmation, `BSA-DISC-001` adjudication, `mappings.v1.json` approval, and `statutory_corpus_chunks` deployment remain open)

---

## 1. Query Classification Audit — `PASS` (with minor edge-case observation)

- **Files Inspected:**
  - `backend/src/evidence_classifier.py` (`classify_evidence_query`, lines 1–150) — **left unchanged** (`0` diff lines in Phase 2); continues to perform deterministic BSA/IEA and evidence-topic classification.
  - `backend/src/evidence_critic/critic.py` (`classify_query_intent_mode`, lines 166–179; `evaluate_coverage`, lines 182–320) — implements `"pure_judicial" | "pure_statutory" | "mixed"`.
  - `backend/app.py` (`/api/analyze`, lines 678–776) — computes `query_mode = classify_query_intent_mode(payload.query, resolver_result)` and `has_stat_support`.
- **Verified Behaviors:**
  1. **Pure judicial bail query with empty BSA results:** `classify_query_intent_mode("bail granted on parity in cheating")` returns `"pure_judicial"`, and `POST /api/analyze` succeeds (`status="ok"`) using verified `judicial_decision` passages.
  2. **Pure statutory query with empty verified BSA results:** `classify_query_intent_mode("Explain Section 63 BSA electronic records")` returns `"pure_statutory"`, and `POST /api/analyze` abstains (`status="abstained"`, `app.py:685`) even when judicial passages or `pending_review` BSA chunks are present.
  3. **Mixed judicial/statutory query without verified BSA:** `classify_query_intent_mode("How do courts grant bail under Section 63 BSA?")` returns `"mixed"`, allowing grounded judicial reasoning (`status="ok"`) while appending `"Statutory Limitation: ..."` to `statutory_notice` (`app.py:766-776`).
  4. **Mixed query with verified judicial and statutory evidence:** By inspection of `app.py:680-683, 766`, when `has_stat_support` is `True`, the statutory limitation notice is omitted; however, no dedicated automated test exercises this positive mixed-verified branch (`PARTIAL` test coverage).
- **Observation (No Silent Fix Applied):** If a query mentions `"65B"` or `"electronic record"` without explicitly naming `BSA`, `IEA`, or `Evidence Act` and without a `BSA_`/`IEA_` ID in `statutory_resolver_result.normalized_ids`, `classify_query_intent_mode()` classifies it as `"pure_judicial"` rather than `"pure_statutory"` (`critic.py:170-177`).

---

## 2. Prompt-Injection Security Audit — `PASS` (Defense-in-Depth)

- **Files Inspected:** `backend/src/generator.py` (`SYSTEM_PROMPT`, `_BOUNDARY_TAG_RE`, `_escape_attr`, `_sanitize_untrusted_text`, `format_retrieved_context`, `build_user_prompt`, `synthesize_reasoning`, lines 1–200).
- **Verified Controls:**
  - Every retrieved chunk is wrapped in `<retrieved_judgment index="..." case_id="..." chunk_id="...">...</retrieved_judgment>` (`generator.py:86-107`).
  - Malformed `case_id` and `chunk_id` attributes are sanitized via `_escape_attr()` (strips `\r`, `\n`, `\x00` and applies `html.escape(..., quote=True)`).
  - Embedded `<retrieved_judgment>`, `<system>`, `<developer>`, `<assistant>`, and `<user_prompt>` tags (and closing variants) in both `query` and retrieved fields are neutralized to `&lt;...&gt;` via `_sanitize_untrusted_text()`.
  - `SYSTEM_PROMPT` is passed via `types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)` separately from `user_prompt` and explicitly instructs the model to treat `<retrieved_judgment>` blocks as untrusted reference material.
  - Original evidence identifiers (`index`, `case_id`, `chunk_id`, `case_title`, `court`, `date`) remain intact for downstream citation auditing.
- **Residual Limitations (Not Claimed Absolute):**
  - `_BOUNDARY_TAG_RE` (`generator.py:50-53`) escapes the 5 named tags (`retrieved_judgment`, `system`, `developer`, `assistant`, `user_prompt`); other arbitrary XML/markdown delimiters (e.g. `<instructions>` or `[INST]`) are not escaped, though they cannot break the `<retrieved_judgment>` boundary.
  - Delimiter escaping is prompt-layer defense-in-depth, not cryptographic isolation; deterministic enforcement against fabricated citations relies on downstream `finalize_response()` (`auditor_gate`), which strips any unverified citation IDs.

---

## 3. Planner Filter Audit — `PASS`

- **Files Inspected:**
  - `backend/src/retriever.py` (`ALLOWED_FILTER_FIELDS`, `ALLOWED_FILTER_OPERATORS`, `FilterValidationError`, `validate_metadata_filters`, `merge_filters`, `retrieve_judgments`, lines 28–86, 189–271).
  - `backend/src/query_planner/planner.py` (`plan_queries`, lines 34–42).
  - `backend/app.py` (`/api/retrieve`, `/api/analyze`).
- **Verified Controls:**
  - Explicit field allowlist: `{"crime_type", "bail_outcome", "bail_type", "court", "bail_cancellation_case"}`.
  - Explicit operator allowlist: `{"eq"}` (rejects `$ne`, nested dicts, or multi-key operator dicts).
  - Strict type checks: `bail_cancellation_case` requires `type(raw_val) is bool`; string fields require `str`, max length `120`, and rejection of `_SQLI_PATTERN`.
  - Invalid filters raise `FilterValidationError` in `plan_queries()` (`planner.py:40`), `merge_filters()` (`retriever.py:194, 209`), and `retrieve_judgments()` (`retriever.py:238`) **before** `get_cached_embedder()`, `get_cached_supabase()`, or `client.rpc("hybrid_search_rrf", rpc_params)` (`retriever.py:252-270`).
  - `rpc_params` passes parameterized named arguments to `hybrid_search_rrf`; no user-supplied identifier or operator enters dynamic SQL, and invalid filters never silently broaden a query (mapped to HTTP `400` in `/api/retrieve` and `/api/analyze`).

---

## 4. Ablation Metric & Dataset Audit — `PARTIAL` / `NOT_MEASURED`

- **Files Inspected:** `backend/eval/metrics.py` (lines 110–330), `backend/eval/run_ablation.py` (lines 1–60, 230–465, 600–700), `backend/eval/eval_queries.v1.jsonl` (13 rows).
- **Metric Formula Verification (`PASS` on math):**
  - `compute_one_retry_uplift()`: correctly tracks `changed_count`/`changed_pct` when `corrective_retries > 0` and top-k case IDs change, and `improved_count`/`declined_count` from `retry_relevance_delta`. (Note: `run_ablation.py` does not populate `retry_relevance_delta`, so `improved_count`/`declined_count` remain `0` in harness runs.)
  - `compute_abstention_precision()`: exact TP/FP/TN/FN confusion matrix for `expected_abstention` vs `abstained`.
  - `compute_citation_recall()`: exact recall/precision over `expected_citations` and `allowed_citations` (retrieved `case_id`s + `case_title`s).
  - `compute_latency_percentiles()`: computes p50/p95 for retrieval, generation, e2e, first-attempt, and retry-inclusive latencies in `live` mode, and returns `"N/A (mock mode)"` in `mock` mode.
  - `evaluate_posthoc_guardrail_compliance()`: structural guardrail/disclaimer/citation-ID compliance check (not semantic NLI faithfulness).
- **Grounding & Reproducibility Classification:**
  - **Dataset:** `backend/eval/eval_queries.v1.jsonl` contains `13` queries (`label_origin: "synthetic_eval_prompt"`), with **no** `expected_citations` labels (`expected_citation_count = 0`).
  - **Reported Mock Metrics (`results.mock.json`, deterministic fixtures, NOT real retrieval/generation):**
    - System A: `query_count=13`, `guardrail_pass_rate_pct=0.0%`, `citation_id_integrity_rate_pct=92.31%`, `abstention_precision.precision_pct=100.0%`, `abstention_precision.recall_pct=25.0%`, `citation_recall.citation_precision_pct=92.31%`.
    - System B: `query_count=13`, `guardrail_pass_rate_pct=100.0%`, `citation_id_integrity_rate_pct=100.0%`, `abstention_precision.precision_pct=100.0%`, `abstention_precision.recall_pct=75.0%`, `citation_recall.citation_precision_pct=100.0%`, `corrective_retries=1`.
  - **Live Retrieval, Live Generation, Labelled Citation Recall (`expected_citations`), and Live p50/p95 Latencies:** **`NOT_MEASURED`**.

---

## 5. Test, Build & Regression Audit — `PASS`

- **Full Backend Pytest Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q --junitxml=...\audit_pytest_report.xml` -> **`172 passed in 17.88s`** (`0` failed, `0` skipped, exit code `0`).
- **Assertion Quality (`backend/tests/test_phase2_rag_and_eval.py`):** Tests contain substantive assertions on HTTP status codes, abstention messages, `statutory_notice`, XML attribute escaping, tag neutralization, `FilterValidationError` across `validate_metadata_filters`/`plan_queries`/`retrieve_judgments`/`/api/retrieve`, and exact metric outputs.
  - *Minor test gaps noted:* positive mixed-query (verified judicial + verified statutory) and explicit `mock_supabase.rpc.assert_not_called()` assertion are not explicitly tested in `test_phase2_rag_and_eval.py`.
- **Frontend Build:** `Set-Location frontend; npm run build` -> exited `0` (`15/15` static pages, `2/2` exported; no frontend files were modified after the build).

---

## 6. Preservation & Integrity Check — `PASS`

- **`is_passage_verified()` & statutory fail-closed behavior:** Unchanged and enforced (`test_bsa_runtime_gate.py`, `test_golden_gates.py`).
- **`git diff --check`:** Exited `0`.
- **`check_release_sync.py --junitxml ...`:** Exited `0` (`RELEASE_SYNC_OK: all 6 protected hashes and documented test counts match.`).
- **Protected SHA-256 Hashes (all verified via `Get-FileHash`):**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3` (`MATCH`)
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5` (`MATCH`)
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9` (`MATCH`)
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9` (`MATCH`)
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F` (`MATCH`)
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3` (`MATCH`)
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4` (`MATCH`)
- **Production Status:** Remains `NOT_PRODUCTION_READY`.
