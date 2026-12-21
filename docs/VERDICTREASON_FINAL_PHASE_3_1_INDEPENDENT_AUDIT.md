# VerdictReason — Final Independent Phase 3.1 Security Verification & Technical Freeze

**Audit Date:** `2026-12-20`
**Status Markers:**
- `LEGAL_REVIEW_PENDING`
- `MIGRATION_NOT_DEPLOYED`
- `PRODUCTION_NOT_READY`

---

## 1. Independent Security & Validator Findings

1. **Comment Stripping, Quoted Strings, Dollar-Quoted Blocks & Malformed SQL (`backend/scripts/check_bsa_migration.py`) — `PASS`**
   - `strip_comments_and_split_statements()` tracks `'...'` (with `''` escapes), `$$...$$`, `-- ...`, and `/* ... */`, and raises `SQLParseError` on unclosed quotes, unclosed block comments, unclosed `$$` blocks, or missing trailing `;`.
   - Independent probes confirmed `named_dollar` (`DO $x$ BEGIN DROP TABLE ... END $x$;`) -> `FAIL` and `two_add_cols` (extra `ALTER TABLE ... ADD COLUMN`) -> `FAIL`.
2. **Unsafe SQL & Unauthorized Statement Rejection — `PARTIAL` (1 Residual Bypass Identified)**
   - Destructive/unexpected top-level statements (`DROP TABLE`, `DROP DATABASE`, `TRUNCATE`, `DELETE`, `UPDATE`, unauthorized `ALTER`, `SELECT 1;`, comment-hidden `DROP TABLE`, repeated constraints) are rejected (`FAIL`).
   - **Residual Bypass (`FAIL` on `CHECK (...)` inner breakout):** In `_IDEMPOTENT_CONSTRAINT_DO_RE` (`backend/scripts/check_bsa_migration.py:42`), `CHECK\s*\((.+)\)` uses greedy `(.+)` without rejecting `;` or PL/pgSQL `PERFORM` / `SELECT` / `RAISE` inside `_check_expr`. An independent adversarial probe replacing `length(trim(document_id)) > 0` with `length(trim(document_id)) > 0); PERFORM pg_sleep(1); SELECT (1=1` returned **`PASS`**.
   - **Narrowly Scoped Fix Recommended (Not Applied in Audit):** Inside `_validate_phase3_statements()`, strip single-quoted literals from `_check_expr` and fail closed if `;`, `PERFORM`, `RAISE`, `SELECT`, or `DO` appears in `_check_expr` (or validate balanced parentheses on `CHECK (...)`).
3. **Migration Idempotency (`backend/sql/bsa_corpus_proposed_phase3.sql`) — `PASS` (Static) / `NOT_VERIFIED` (Live PostgreSQL)**
   - All four constraints (`chk_stat_verification_status_phase3`, `chk_stat_reviewer_sign_off_provenance`, `chk_stat_source_doc_hash_hex64`, `chk_stat_provenance_anchors`) are wrapped in `DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '...' AND conrelid = 'statutory_corpus_chunks'::regclass) THEN ALTER TABLE ... ADD CONSTRAINT ...; END IF; END $$;` without dropping or weakening constraints.
   - Live PostgreSQL execution remains `NOT_VERIFIED` (`MIGRATION_NOT_DEPLOYED`).
4. **Dry-Run Isolation — `PASS`**
   - `check_bsa_migration.py` performs zero database connections and executes zero SQL/DDL; `live_database_execution` is explicitly reported as `NOT_VERIFIED`.

---

## 2. Regression, Build & Integrity Verification — `PASS`

- **Full Backend Pytest Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`198 passed in 48.16s`** (`0` failed, `0` skipped, exit code `0`).
- **Frontend Production Build:** `npm --prefix frontend run build` -> exited `0` (`15/15` static pages, `2/2` exported).
- **Release Synchronization Check:** `check_release_sync.py --junitxml ...` -> exited `0` (`RELEASE_SYNC_OK: all 6 protected hashes and documented test counts match.`).
- **Git Diff Check:** `git diff --check` -> exited `0`.
- **Protected SHA-256 Hashes (all `MATCH`, unchanged):**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3`
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3`
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4`

---

## 3. Technical Freeze Recommendation

- **Recommendation:** **CONDITIONAL TECHNICAL FREEZE — APPLY ONE-LINE `CHECK (...)` BREAKOUT FIX BEFORE FREEZING VALIDATOR, THEN FREEZE CODEBASE.**
- **Rationale:** All application runtime, security, human-review, annotation, frontend, and test gates (`198 passed`, `15/15` static pages, `6/6` protected hashes intact) are ready for external handoff. Applying the single narrowly scoped fix in `check_bsa_migration.py` (rejecting `;`, `PERFORM`, `RAISE`, `SELECT`, and `DO` inside `_check_expr` outside single-quoted literals) closes the only remaining validator bypass; after that, freeze all feature work until qualified human legal review (`172` entries / `184` chunks), `BSA-DISC-001` adjudication, post-`2025-10-06` source verification, `eval_queries.v2.jsonl` human annotation, live evaluation, and authorized DBA deployment are completed.
