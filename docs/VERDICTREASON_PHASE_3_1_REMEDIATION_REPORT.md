# VerdictReason — Phase 3.1 SQL Migration Validator Security Remediation Report

**Report Date:** `2026-12-20`
**Status Markers:**
- `LEGAL_REVIEW_PENDING`
- `MIGRATION_NOT_DEPLOYED`
- `PRODUCTION_NOT_READY`

---

## 1. Remediated Findings
1. **Unsafe SQL Statement Rejection (`backend/scripts/check_bsa_migration.py`):**
   - Replaced substring-only checks with `strip_comments_and_split_statements()` (fail-closed on unclosed `'...'`, `/* ... */`, `$$...$$`, and missing trailing `;`) and `_validate_phase3_statements()`.
   - Enforces an explicit two-form allowlist (`ALTER TABLE statutory_corpus_chunks ADD COLUMN IF NOT EXISTS ...` and `DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '...' AND conrelid = 'statutory_corpus_chunks'::regclass) THEN ALTER TABLE statutory_corpus_chunks ADD CONSTRAINT ... CHECK (...); END IF; END $$;`) and rejects forbidden keywords (`DROP`, `TRUNCATE`, `DELETE`, `UPDATE`, `INSERT`, `MERGE`, `GRANT`, `REVOKE`, `CREATE`, `COPY`, `EXECUTE`, `CALL`, `REPLACE`, `VACUUM`, `REINDEX`, `CLUSTER`), unauthorized `ALTER` actions, and extra statements.
   - Zero database connections and zero SQL/DDL execution (`live_database_execution` remains `NOT_VERIFIED`).
2. **Migration Idempotency (`backend/sql/bsa_corpus_proposed_phase3.sql`):**
   - Wrapped all four `ADD CONSTRAINT` statements (`chk_stat_verification_status_phase3`, `chk_stat_reviewer_sign_off_provenance`, `chk_stat_source_doc_hash_hex64`, `chk_stat_provenance_anchors`) in `DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = '...' AND conrelid = 'statutory_corpus_chunks'::regclass) THEN ... END IF; END $$;` without dropping or weakening existing constraints.
3. **Adversarial Regression Tests (`backend/tests/test_phase3_integration.py`):**
   - Added 15 new test cases (`test_adversarial_sql_rejected_by_migration_validator` x 13 parametrized cases, `test_missing_required_constraint_and_repeated_constraint_rejected`, and `test_valid_phase3_migration_is_idempotent_and_passes`).
   - Verified rejection of `DROP TABLE` (including the audit reproducer), `DROP DATABASE`, `TRUNCATE`, `DELETE`, `UPDATE`, unauthorized `ALTER`, extra statements, comment-hidden `DROP TABLE`, malformed SQL, missing constraints, and repeated constraint definitions.

## 2. Verification Results
- **Full Backend Pytest Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`198 passed in 53.48s`** (`0` failed, `0` skipped, exit code `0`).
- **Migration Dry-Run Validator:** `Set-Location backend; ..\.venv\Scripts\python.exe scripts/check_bsa_migration.py --dry-run` -> exited `0` (`DEPLOYMENT_STATUS: NOT_DEPLOYED`, `OVERALL_STATUS: PASS`, `live_database_execution: NOT_VERIFIED`).
- **Frontend Production Build:** `npm --prefix frontend run build` -> exited `0` (`15/15` static pages, `2/2` exported).
- **Release Synchronization Check:** `check_release_sync.py` -> exited `0` (`RELEASE_SYNC_OK: all 6 protected hashes and documented test counts match.`).
- **Git Diff Check:** `git diff --check` -> exited `0`.
- **Protected SHA-256 Hashes (all `MATCH`, unchanged):**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3`
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3`
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4`
