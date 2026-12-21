# VerdictReason — BSA Database Deployment Readiness Report

**Status:** **`PENDING_AUTHORIZATION`** (`NOT_DEPLOYED`)

- **DDL Inspected:** `backend/sql/bsa_corpus_proposed.sql` (`statutory_corpus_chunks`, `VECTOR(384)`, HNSW + GIN + `verification_status` `CHECK` constraint defaulting to `'pending_review'`).
- **Ingestion & Runtime Safeguards:** `bsa_ingest.py` is offline-only; `is_passage_verified()` and `filter_verified_statutory_results()` reject any unverified statutory passage from `/api/retrieve` and `/api/analyze`.
- **Preconditions Before Execution:** Closure of Dependencies `1`–`4`, explicit DBA/operator deployment authorization, isolated staging migration + rollback verification (`DROP TABLE IF EXISTS statutory_corpus_chunks;`), and verified-only ingestion.
