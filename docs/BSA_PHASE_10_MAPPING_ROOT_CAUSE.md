# VerdictReason — Phase 10: Mapping Root Cause

- **Finding:** `backend/src/statutory_resolver/data/mappings.v1.json` contains `0` entries.
- **Root Cause (Intentional Fail-Closed Design):** Phase 3A/3A.1 intentionally left `mappings.v1.json` unpopulated (`0` entries) so that model-generated or unverified IEA->BSA / IPC->BNS / CrPC->BNSS equivalences cannot enter production retrieval. `synthetic_mappings.v1.json` is isolated strictly for automated tests.
- **Corpus-Level Chunk Mapping:** In contrast, all `172` BSA statutory entries map cleanly to all `184` chunks (`0` duplicates, `0` orphans, `0` broken references) in `docs/BSA_FINAL_MAPPING_COVERAGE_MATRIX.csv`.
