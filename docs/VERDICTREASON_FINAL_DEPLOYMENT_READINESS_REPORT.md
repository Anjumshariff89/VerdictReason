# VerdictReason — Final Deployment Readiness Report

**Execution Date:** `2026-12-21`
**Deployment Status:** `NOT_DEPLOYED` (`DRY_RUN_PASSED`, `AWAITING_DBA_REVIEW`, `AWAITING_DEPLOYMENT_AUTHORIZATION`)

---

## 1. Migration Ordering, Constraints & Dry-Run
1. `backend/sql/bsa_corpus_proposed.sql` (base `statutory_corpus_chunks` table, HNSW + GIN + composite indexes).
2. `backend/sql/bsa_corpus_proposed_phase3.sql` (idempotent `pg_constraint`-guarded constraints for `verification_status`, Boolean `reviewer_sign_off` + provenance, 64-hex `source_doc_hash`, and page/source anchors).
- **Dry-Run (`scripts/check_bsa_migration.py --dry-run`):** Exited `0` (`DEPLOYMENT_STATUS: NOT_DEPLOYED`, `OVERALL_STATUS: PASS`, `live_database_execution: NOT_VERIFIED`).

## 2. DBA Deployment, Backup, Least-Privilege & Operations Checklist
- **Pre-Deployment:** Verify `172/172` entries `human_verified`, `BSA-DISC-001` resolved, post-`2025-10-06` currency verified, and take full PostgreSQL/Supabase snapshot backup.
- **Least-Privilege & Env:** Configure `ENVIRONMENT=production`, `AUDIT_HMAC_SECRET` (`>= 32` chars), `ALLOWED_ORIGINS`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`; restrict `statutory_corpus_chunks` writes to authorized ingestion role only.
- **Ingestion:** Run `bsa_ingest.py` in verified-only mode (rejecting `pending_review` or unsigned chunks).
- **Rollback & Monitoring:** Roll back via snapshot restore or `DROP TABLE statutory_corpus_chunks` (only if newly created); monitor `/health`, `429`/`413` rates, and `AgentTrace` guardrail audits.
