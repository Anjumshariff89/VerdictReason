# VerdictReason — Phase 14: Database Activation Plan

- **Target DDL:** `backend/sql/bsa_corpus_proposed.sql` (`statutory_corpus_chunks`, `VECTOR(384)`, HNSW + GIN + `verification_status` `CHECK` constraint).
- **Live State:** **NOT DEPLOYED** (`bail_judgment_chunks` isolated and unaffected).
- **Activation Sequence (Only After Phase 12 & 13 Closure + Operator Authorization):**
  1. Apply `bsa_corpus_proposed.sql` in an isolated staging/test DB first and verify schema + indexes.
  2. Run verified-only ingestion (`bsa_ingest.py`) filtering strictly for `human_verified` + `reviewer_sign_off=True`.
  3. Enable `retriever.py` statutory retrieval only after post-migration integration tests pass.
- **Rollback:** `DROP TABLE IF EXISTS statutory_corpus_chunks;` (zero impact on `bail_judgment_chunks`).
