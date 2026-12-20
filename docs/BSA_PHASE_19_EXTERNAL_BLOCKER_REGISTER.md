# VerdictReason — Phase 19: External Blocker Register

1. **External Operator (Networked Browser):** Download post-`2025-10-06` India Code consolidated BSA PDF, eGazette amendments/corrigenda, and MHA `S.O. 849(E)` into `backend/data/raw/bsa/incoming/` with SHA-256 (`docs/BSA_PHASE_16_SOURCE_ACQUISITION_PLAN.md`).
2. **Qualified Indian Legal Reviewers:** Review all `172` entries / `184` chunks (`docs/BSA_PHASE_17_REVIEWER_ENGAGEMENT_PACKAGE.md`), adjudicate `BSA-DISC-001` (`docs/BSA_PHASE_18_DISC_001_ADJUDICATION_REPORT.md`), and approve statutory equivalences for `mappings.v1.json`.
3. **Release Owner / DBA:** Authorize and execute `backend/sql/bsa_corpus_proposed.sql` in staging then production only after blockers `1` and `2` close (`docs/BSA_PHASE_14_DATABASE_ACTIVATION_PLAN.md`).
