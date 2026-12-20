# VerdictReason — Phase 8: External Dependency Register

| Dependency ID | External Party / Resource | Scope | Current Status | Blocking Impact |
| :--- | :--- | :--- | :--- | :--- |
| `EXT-DEP-01` | Qualified Indian Legal Reviewers | Word-for-word verification, sign-off, and `BSA-DISC-001` adjudication across `172` entries / `184` chunks | `PENDING_EXTERNAL_HUMAN_REVIEW` | Blocks `human_verified` promotion & production |
| `EXT-DEP-02` | Interactive Browser Access to `indiacode.nic.in` & `egazette.gov.in` | Post-`2025-10-06` consolidated BSA PDF, amending Acts, corrigenda, and `S.O. 849(E)` PDF | `SOURCE_UNAVAILABLE` | Blocks `VERIFIED_CURRENT` currency confirmation |
| `EXT-DEP-03` | Release Owner / DB Administrator | Authorization & execution of `backend/sql/bsa_corpus_proposed.sql` after `EXT-DEP-01`/`02` | `BLOCKED` | Blocks live Supabase `statutory_corpus_chunks` deployment |
