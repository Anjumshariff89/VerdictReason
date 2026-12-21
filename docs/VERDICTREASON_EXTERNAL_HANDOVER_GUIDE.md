# VerdictReason — External Handover Guide

**Handover Date:** `2026-12-21`
**Technical Baseline:** `TECHNICAL_FREEZE_APPROVED` (`210 passed` backend `pytest`, Next.js `15.5.29` `15/15` static pages, `LIVE_SUPABASE_VERIFIED`, `LIVE_GEMINI_VERIFIED`, `LIVE_HTTP_VERIFIED`, `BROWSER_E2E_VERIFIED`, `AUTHENTICATION_VERIFIED`)
**Legal & Production Status:** `LEGAL_REVIEW_PENDING`, `DEPLOYMENT_APPROVAL_PENDING`, **`PRODUCTION_NOT_READY`**

---

## 1. Project Architecture & Current Capabilities
VerdictReason is an Indian bail-jurisprudence and statutory RAG platform built with:
- **Backend (`backend/app.py`):** FastAPI service exposing `/health`, `/api/retrieve`, `/api/analyze`, and `/api/auth/*` (Supabase Auth proxy). Uses hybrid vector + FTS retrieval (`backend/src/retriever.py`) over Supabase `bail_judgment_chunks` (`256` indexed rows verified live), query planning (`backend/src/query_planner/`), evidence critic & intent classification (`backend/src/evidence_critic/`), Gemini synthesis (`backend/src/generator.py`, `gemini-2.5-flash` verified live), and deterministic citation auditing (`backend/src/auditor_gate/`).
- **Frontend (`frontend/`):** Next.js `15.5.29` static export (`output: "export"`, `15/15` pages) with Supabase-backed authentication (`AppShell.tsx`, `LoginModal.tsx`), `CoverageStateBanner.tsx`, and `CaseReferenceCard.tsx` (inline `chunk_id` provenance drawer).

---

## 2. Judicial Bail Research vs. BSA Statutory Retrieval
VerdictReason strictly separates its two knowledge paths:
1. **Judicial Bail-Judgment Research (`JUDICIAL_RESEARCH_TECHNICALLY_VERIFIED`):**
   - Operates independently of BSA statutory approval over `bail_judgment_chunks`.
   - Verified end-to-end over live HTTP and Playwright (`JUDICIAL_RESULTS_AVAILABLE`, grounded `cited_cases`, `chunk_id` provenance).
2. **BSA Statutory Retrieval (`BSA_FAIL_CLOSED_VERIFIED`):**
   - Remains **fail-closed** until qualified human legal verification is complete.
   - `bsa_statutory_chunks` is not deployed in Supabase (`PGRST205`), `mappings.v1.json` has `0` entries, and `0 / 172` BSA entries / `0 / 184` chunks have legal sign-off.
3. **Three Query Modes (`MIXED_QUERY_HANDLING_VERIFIED`):**
   - **Pure Judicial (`pure_judicial`):** Returns grounded judicial analysis and citations.
   - **Pure Statutory (`pure_statutory`):** Drops unverified BSA passages and returns `status="abstained"` with `STATUTORY_EVIDENCE_BLOCKED / STATUTORY_VERIFICATION_PENDING`.
   - **Mixed (`mixed`):** Returns grounded judicial findings (`MIXED_RESPONSE_PARTIAL`) alongside an explicit `"Statutory Limitation: ..."` notice while keeping unverified BSA text blocked.

---

## 3. How the Statutory Fail-Closed Safeguard Works
- **Runtime Gate (`backend/src/evidence_critic/critic.py`):** `is_passage_verified()` and `filter_verified_statutory_results()` reject any statutory passage unless:
  1. `verification_status == "human_verified"`
  2. `reviewer_sign_off is True` (strict Boolean `True`; missing, `False`, `"true"`, `1`, `None` are rejected)
  3. Zero unresolved discrepancies (any unresolved `discrepancy_id`, including `BSA-DISC-001`, blocks verification).
- **Auditor Gate (`backend/src/auditor_gate/`):** Strips fabricated `case_id` citations (`removed_citations`), attaches statutory transition notices, and sanitizes `AgentTrace` via `sanitize_trace()`.

---

## 4. Accessing & Using the BSA Reviewer Workspace (`OPEN-03`)
- **Workspace File:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` (`172` entries, `184` chunks).
- **Offline CLI Module:** `backend/src/bsa_workspace.py` (strictly offline local use; tamper-evident SHA-256 audit hash chain verified via `verify_audit_trail()`).
- **Preliminary Batches:** `backend/data/processed/bsa_phase4/preliminary_review_batches.json` (`4` batches, `171` eligible entries; `BSA_CL_143` held pending `BSA-DISC-001`).
- **Recording Evidence & Decisions:**
  - Reviewers must inspect the statutory entry, its mapped chunks, page anchors, and `source_doc_hash` against authenticated official BSA sources.
  - Record genuine findings, supporting authoritative evidence, non-placeholder reviewer identity, valid ISO date, and explicit `reviewer_sign_off=True` (strict Boolean) only after independent verification.
  - Never alter protected baseline files directly; use `bsa_workspace.py` and verify `verify_audit_trail()` after review sessions.

---

## 5. Handling `BSA-DISC-001` (`OPEN-04`)
- **Register:** `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`
- **Evidence Package:** `docs/VERDICTREASON_BSA_DISC_001_EVIDENCE_PACKAGE.md`, `docs/BSA_DISC_001_SECTION_143_2_FINAL_ADJUDICATION.md`
- **Issue:** Section `143(2)` line-wrap/hyphenation variance (`a2023-47.pdf` Page `46` `"...examination -in-\nchief."` vs. `sec_143__part_0` `"...examination-in-chief."` vs. `BSA_2023_Original_Gazette.pdf` Page `40` `"his examination-in-chief."`).
- **Action:** Qualified Indian legal reviewer must adjudicate via `adjudicate_section_143_discrepancy()` in `backend/src/bsa_workspace.py` and record a signed `DiscrepancyRecord` (`resolved=True`) before `BSA_CL_143` can be unblocked.

---

## 6. Completing Cross-Statute Mapping Approvals (`OPEN-05`)
- **Register & Module:** `backend/data/processed/bsa_offline/MAPPING_APPROVAL_REGISTER.json`, `backend/src/mapping_approval.py`
- **Protected Mappings File:** `backend/src/statutory_resolver/data/mappings.v1.json` (currently `0` entries).
- **Action:** Mapping approval is independent of BSA entry review. Qualified legal reviewers and technical owners must either approve verified mappings in `MAPPING_APPROVAL_REGISTER.json` or formally confirm cross-statute mapping remains disabled.

---

## 7. Performing the 10-Query Human Evaluation (`OPEN-06`)
- **Dataset & Workflow:** `backend/eval/eval_queries.v2.jsonl` (`10` queries, currently `PENDING_HUMAN_ANNOTATION`) and `backend/eval/annotation_workflow.py`.
- **Guide:** `docs/VERDICTREASON_HUMAN_ANNOTATION_GUIDE.md`
- **Steps:**
  1. Qualified legal annotators populate `expected_case_ids`, `expected_citations`, and ground-truth fields via `annotation_workflow.py` until `10/10` are `APPROVED`.
  2. Run live evaluation in a networked environment:
     ```powershell
     Set-Location backend
     ..\.venv\Scripts\python.exe eval/run_ablation.py --live
     ```

---

## 8. DBA & Security Approval Before Deployment (`OPEN-07`)
- **Proposed DDL:** `backend/sql/bsa_corpus_proposed.sql` followed by `backend/sql/bsa_corpus_proposed_phase3.sql` (idempotent `pg_constraint`-guarded constraints).
- **Pre-Deployment Dry-Run Validator:**
  ```powershell
  Set-Location backend
  ..\.venv\Scripts\python.exe scripts/check_bsa_migration.py --dry-run
  ```
- **Required Sequence:**
  1. Confirm `172/172` entries `human_verified` (`reviewer_sign_off=True`) and `BSA-DISC-001` `resolved=True`.
  2. Take a full Supabase database backup.
  3. Execute `bsa_corpus_proposed.sql`, then `bsa_corpus_proposed_phase3.sql`.
  4. Run verified-only ingestion via `backend/src/bsa_ingest.py`.
  5. Verify post-deployment row counts, constraints, and production secrets (`ALLOWED_ORIGINS`, `ENVIRONMENT`, `SUPABASE_*`, `GEMINI_API_KEY`) before issuing written release authorization.
