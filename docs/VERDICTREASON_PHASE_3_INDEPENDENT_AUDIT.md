# VerdictReason — Phase 3 Independent Security and Integrity Audit

**Audit Date:** `2026-12-20`
**Status Markers:**
- `MIGRATION_NOT_DEPLOYED`
- `LEGAL_REVIEW_PENDING`
- `PRODUCTION_NOT_READY`

---

## 1. Mapping Approval Separation Audit (`backend/src/mapping_approval.py`) — `PASS`

- **Independence from BSA Entry Review:** `MappingApprovalRegister` (`MAPPING_APPROVAL_REGISTER.json`) is stored and validated separately from `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` and preserves `backend/src/statutory_resolver/data/mappings.v1.json` untouched (`0` entries).
- **`BSA-DISC-001` Isolation:** Verified via `test_mapping_approval_rejects_incomplete_or_fabricated_identities_and_isolates_disc_001` (`backend/tests/test_phase3_integration.py`) — `MappingApprovalRecord` includes `independent_of_bsa_entry_discrepancies=True` and does not block unrelated mapping approvals on `BSA-DISC-001`.
- **Approval Validation:** `_enforce_mapping_approval_rules()` enforces non-placeholder `reviewer_id`, `reviewer_name`, `reviewer_qualification`, `signature_reference`, `evidence_references`, past/present `review_timestamp`, and `ConfigDict(extra="forbid")`, plus SHA-256 hash-chained `MappingAuditEvent` entries.
- **Statutory Gate Enforcement:** `bypasses_statutory_verification=True` raises `ValueError`, and `is_passage_verified()` remains enforced (`PASS`).

---

## 2. SQL Migration & Dry-Run Validator Audit — `PARTIAL`

### A. `backend/sql/bsa_corpus_proposed_phase3.sql`
- **`verification_status` constraint (`chk_stat_verification_status_phase3`):** `PASS` — explicitly restricts to `'pending_review'`, `'human_verified'`, `'rejected'`, `'discrepancy_found'`, `'awaiting_legal_confirmation'`.
- **Strict Boolean sign-off (`chk_stat_reviewer_sign_off_provenance`):** `PASS` — `reviewer_sign_off BOOLEAN NOT NULL DEFAULT FALSE`, requires `TRUE` only when `verification_status = 'human_verified'`, `reviewer_identity` is non-empty (`>= 2` trimmed chars), and `review_timestamp IS NOT NULL`.
- **Source hash format (`chk_stat_source_doc_hash_hex64`):** `PASS` — enforces `^[0-9a-fA-F]{64}$` on both `source_doc_hash` and `source_hash`.
- **Provenance & base schema compatibility:** `PASS` — compatible with `statutory_corpus_chunks` in `bsa_corpus_proposed.sql` and checks `document_id`, `source_url`, `source_authority`, `page_start`, and `page_end`.
- **Idempotency:** **`PARTIAL`** — `ADD COLUMN IF NOT EXISTS` is idempotent, but the four `ADD CONSTRAINT chk_stat_...` statements are not wrapped in `DO $$ ... EXCEPTION WHEN duplicate_object` or preceded by `DROP CONSTRAINT IF EXISTS`, so re-executing the script on an already-migrated PostgreSQL database would fail on duplicate constraint names.
- **Live PostgreSQL DDL execution:** **`NOT_VERIFIED`** (no database connection or DDL executed, per `MIGRATION_NOT_DEPLOYED`).

### B. `backend/scripts/check_bsa_migration.py`
- **Dry-run safety (zero DB connections):** `PASS` — reads files only; `live_database_execution` is reported as `NOT_VERIFIED`.
- **Required constraints, duplicate constraints, & `NOT_DEPLOYED` state:** `PASS` — verified on `bsa_corpus_proposed.sql` and `bsa_corpus_proposed_phase3.sql` (`OVERALL_STATUS: PASS`, `DEPLOYMENT_STATUS: NOT_DEPLOYED`).
- **Unexpected SQL statements / unsafe DDL rejection:** **`FAIL`** — independent test passing a temporary SQL file containing `DROP TABLE statutory_corpus_chunks;` alongside the required constraint strings returned `OVERALL_STATUS: PASS`. Because `validate_bsa_migrations()` relies on substring/regex checks for required clauses rather than an explicit statement allowlist or destructive-DDL denylist (`DROP`, `TRUNCATE`, `DELETE`, `UPDATE`, `INSERT`), unsafe DDL is not rejected.

---

## 3. Citation-Frequency Prioritization Audit (`backend/src/bsa_workspace.py`) — `PASS`

- **Verified via code inspection and `test_citation_frequency_prioritization_preserves_audit_and_verification_state`:**
  - Processes all `172` entries (`len(ranked) == 172`).
  - Deterministic ranking by `(-citation_count, entry_id)`.
  - Deduplicates repeated mentions within the same `chunk_id`/`case_id` and safely skips non-dict or empty records.
  - Retains zero-citation entries (`citation_count=0`).
  - Preserves `source_page_references`, `source_doc_hash`, and `audit_trail` (`verify_audit_trail(ws)` passes).
  - Read-only: does not mutate `verification_status` or `reviewer_sign_off`, and attaches `prioritization_disclaimer`.

---

## 4. Frontend Provenance & Coverage Audit — `PASS` (Static/Code) / `NOT_VERIFIED` (Live Browser)

- **Files Inspected:** `frontend/src/types/bail.ts`, `frontend/src/components/CaseReferenceCard.tsx`, `frontend/src/components/CoverageStateBanner.tsx`, `frontend/src/app/search/page.tsx`, `frontend/src/app/analysis/page.tsx`.
- **Provenance & Missing Metadata (`PASS`):** Clickable `<button type="button">` (`aria-expanded`, `aria-label`) toggles the `Chunk provenance details` region, showing `Chunk ID`, `Case / Entry ID`, `Source Document`, `Page Anchor`, `Source Hash`, and `Verification Status` with `"Not available in response"` when absent (never fabricates metadata).
- **Citation & Coverage Distinction (`PASS`):** Distinguishes `Judicial Case-Law` vs `BSA Statutory Citation` vs `Historical IEA Citation` badges, and `CoverageStateBanner.tsx` separates `Judicial coverage insufficient`, `BSA statutory fail-closed`, and `Verified evidence available` (`aria-live="polite"`). Unverified BSA passages default to `pending_review` and are never counted as `human_verified`.
- **Live Browser Interactive Verification:** **`NOT_VERIFIED`** in this audit (TypeScript/Next.js production build verified `15/15` static pages).

---

## 5. Regression, Build & Integrity Verification — `PASS`

- **Full Backend Pytest Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`183 passed in 46.93s`** (`0` failed, `0` skipped, exit code `0`).
- **Migration Dry-Run Validator:** `scripts/check_bsa_migration.py --dry-run` -> exited `0` (`DEPLOYMENT_STATUS: NOT_DEPLOYED`, `OVERALL_STATUS: PASS`).
- **Frontend Production Build:** `npm --prefix frontend run build` -> exited `0` (`15/15` static pages, `2/2` exported).
- **Release Synchronization Check:** `scripts/check_release_sync.py --junitxml ...` -> exited `0` (`RELEASE_SYNC_OK: all 6 protected hashes and documented test counts match.`).
- **Git Diff Check:** `git diff --check` -> exited `0`.
- **Protected SHA-256 Hashes (all `MATCH`, unchanged):**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3`
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3`
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4`
