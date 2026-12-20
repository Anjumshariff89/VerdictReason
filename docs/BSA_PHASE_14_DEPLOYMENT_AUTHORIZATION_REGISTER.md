# VerdictReason — Phase 14: Deployment Authorization Register

| Gate | Required Approver | Precondition | Current Status |
| :--- | :--- | :--- | :--- |
| `AUTH-01` Legal Corpus Sign-Off | Qualified Indian Legal Reviewer | `172/172` `human_verified`, `BSA-DISC-001` resolved | `PENDING_EXTERNAL_HUMAN_REVIEW` |
| `AUTH-02` Currency Sign-Off | Source Verification Reviewer | Post-`2025-10-06` India Code & eGazette verified | `UNVERIFIED` (`SOURCE_UNAVAILABLE`) |
| `AUTH-03` Mapping Sign-Off | Qualified Legal Reviewer & Backend Lead | Verified `mappings.v1.json` entries | `BLOCKED` (`0` entries) |
| `AUTH-04` DB Migration Execution | Release Owner / DB Admin | `AUTH-01`–`03` closed + explicit migration authorization | `AWAITING_AUTHORIZATION` |
