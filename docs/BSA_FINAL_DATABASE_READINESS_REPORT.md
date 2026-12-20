# VerdictReason — Phase 5: Database Readiness Report

- **Proposed Schema:** `backend/sql/bsa_corpus_proposed.sql` (`statutory_corpus_chunks` with `VECTOR(384)`, HNSW index `idx_stat_chunks_embedding_hnsw`, GIN index `idx_stat_chunks_fts_gin`, verification index `idx_stat_chunks_doc_type_verif`, and `verification_status` `CHECK ('pending_review', 'human_verified', 'rejected')` defaulting to `'pending_review'`).
- **Deployment Status:** **NOT DEPLOYED** (`statutory_corpus_chunks` has not been applied to live Supabase; `backend/src/retriever.py` queries `bail_judgment_chunks` only).
- **Database Readiness Verdict:** `BLOCKED_PENDING_LEGAL_REVIEW_AND_MIGRATION_AUTHORIZATION`.
