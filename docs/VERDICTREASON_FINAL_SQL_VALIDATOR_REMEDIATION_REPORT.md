# VerdictReason — Final SQL Validator Bypass Remediation Report

**Report Date:** `2026-12-20`
**Status Markers:**
- `LEGAL_REVIEW_PENDING`
- `MIGRATION_NOT_DEPLOYED`
- `PRODUCTION_NOT_READY`

---

## 1. Confirmed Vulnerability Remediated (`backend/scripts/check_bsa_migration.py`)
- **Vulnerability:** `_IDEMPOTENT_CONSTRAINT_DO_RE` used greedy `CHECK\s*\((.+)\)` without balanced parenthesis or inner PL/pgSQL statement checking, allowing `length(trim(document_id)) > 0); PERFORM pg_sleep(1); SELECT (1=1` to pass validation.
- **Fix Applied:** Added `_validate_check_expression(check_expr)` called from `_validate_phase3_statements()`:
  - Walks `check_expr` tracking single-quoted literals (`'...'` with `''` escapes) and parenthesis depth (`depth = 1` at `CHECK (`).
  - Fails closed if `depth <= 0` before end of expression (early `)` breakout), `depth != 1` at end, or unclosed string literal.
  - Strips single-quoted literals and rejects `;` as well as PL/pgSQL / SQL keywords (`PERFORM`, `SELECT`, `RAISE`, `DO`, `BEGIN`, `END`, `IF`, `THEN`, `ELSE`, `ELSIF`, `LOOP`, `WHILE`, `FOR`, `RETURN`, `EXIT`, `CONTINUE`, `EXECUTE`, `DECLARE`).

## 2. Independent Adversarial Probe & Test Results
- **Independent Adversarial Probes (`PASS`):**
  - `perform_in_check` (`...); PERFORM pg_sleep(1); SELECT (1=1`): **`FAIL`** (rejected)
  - `raise_in_check` (`...); RAISE NOTICE 'x'; SELECT (1=1`): **`FAIL`** (rejected)
  - `named_dollar` (`DO $x$ BEGIN DROP TABLE ... END $x$;`): **`FAIL`** (rejected)
  - `quoted_literal_safe` (valid `bsa_corpus_proposed_phase3.sql`): **`PASS`**
- **Regression Tests (`backend/tests/test_phase3_integration.py` — `PASS`):**
  - Added 5 parametrized `CHECK`-breakout tests (`audit_reproducer_perform_select`, `raise_notice_breakout`, `nested_do_breakout`, `semicolon_in_check`, `comment_masked_breakout`) in `test_check_expression_breakout_variations_rejected`.

## 3. Full Verification Summary
- **Full Backend Pytest Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`203 passed in 62.96s`** (`0` failed, `0` skipped, exit code `0`). — **`PASS`**
- **Migration Dry-Run Validator:** `Set-Location backend; ..\.venv\Scripts\python.exe scripts/check_bsa_migration.py --dry-run` -> exited `0` (`DEPLOYMENT_STATUS: NOT_DEPLOYED`, `OVERALL_STATUS: PASS`, `live_database_execution: NOT_VERIFIED`). — **`PASS`** (dry-run) / **`NOT_VERIFIED`** (live PostgreSQL DDL)
- **Frontend Production Build:** `npm --prefix frontend run build` -> exited `0` (`15/15` static pages, `2/2` exported). — **`PASS`**
- **Release Synchronization Check:** `check_release_sync.py` -> exited `0` (`RELEASE_SYNC_OK: all 6 protected hashes and documented test counts match.`). — **`PASS`**
- **Git Diff Check:** `git diff --check` -> exited `0`. — **`PASS`**
- **Protected SHA-256 Hashes (all `MATCH`, unchanged) — `PASS`:**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3`
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3`
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4`

## 4. Technical Freeze Recommendation
- **Recommendation:** **TECHNICAL FREEZE APPROVED.** All security, validator, backend (`203 passed`), frontend (`15/15` static pages), release-sync, and protected-hash gates pass. Freeze codebase pending external human legal review (`172` entries / `184` chunks), `BSA-DISC-001` adjudication, post-`2025-10-06` source verification, `eval_queries.v2.jsonl` human annotation, live evaluation, and authorized DBA deployment.
