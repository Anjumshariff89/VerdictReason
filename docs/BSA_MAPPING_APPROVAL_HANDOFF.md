# VerdictReason — BSA Mapping Approval Handoff

**Status:** **`PENDING_AUTHORIZATION`** (`0` approved entries in `backend/src/statutory_resolver/data/mappings.v1.json`)

- **Scope Assessment:** Core judicial bail-order retrieval (`bail_judgment_chunks`) and standalone BSA statutory lookup operate safely with `0` entries in `mappings.v1.json` (`StatutoryResolver` returns `no_match` / `transition_notice` without fabricating legal equivalences).
- **Approval Requirement:** If cross-statute transition mapping (`IPC <-> BNS`, `CrPC <-> BNSS`, `IEA <-> BSA`) is required for production, qualified Indian legal reviewers must author and sign off evidence-backed mappings before populating `mappings.v1.json`.
