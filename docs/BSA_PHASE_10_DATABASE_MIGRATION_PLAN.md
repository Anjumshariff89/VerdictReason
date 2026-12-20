# VerdictReason — Phase 10: Database Migration Plan

- **Target DDL:** `backend/sql/bsa_corpus_proposed.sql` (`statutory_corpus_chunks`).
- **Preconditions (All Must Pass Before Execution):**
  1. `172 / 172` entries and `184 / 184` chunks transitioned to `human_verified` with `reviewer_sign_off=True`.
  2. `BSA-DISC-001` resolved (`status="resolved"`, `resolved=True`).
  3. Post-`2025-10-06` statutory currency confirmed against India Code & eGazette.
  4. Explicit operator migration authorization.
- **Idempotency & Rollback:** DDL uses `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`; rollback is `DROP INDEX IF EXISTS ...; DROP TABLE IF EXISTS statutory_corpus_chunks;` (with `bail_judgment_chunks` completely untouched).
- **Current Status:** `AWAITING_AUTHORIZATION` (not executed against live Supabase).
