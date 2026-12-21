# VerdictReason — Final DBA Deployment Handover

**Date:** `2026-12-21`
**Migration Status:** `NOT_DEPLOYED` (`DRY_RUN_PASSED`)

1. **Migration Order:** (1) `backend/sql/bsa_corpus_proposed.sql` -> (2) `backend/sql/bsa_corpus_proposed_phase3.sql`.
2. **Pre-Deployment Gates:** Confirm `172/172` entries `human_verified`, `BSA-DISC-001` `resolved=True`, post-`2025-10-06` currency verified, and take a full database backup snapshot.
3. **Dry-Run Check:** `Set-Location backend; ..\.venv\Scripts\python.exe scripts/check_bsa_migration.py --dry-run` (`OVERALL_STATUS: PASS`, `DEPLOYMENT_STATUS: NOT_DEPLOYED`).
4. **Execution & Ingestion:** Apply migrations under DBA authorization, then run `bsa_ingest.py` in verified-only mode; record approver, timestamp, environment, verification SQL counts, and rollback readiness.
