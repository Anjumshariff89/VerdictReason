# VerdictReason — Phase 10: Proposed Mapping Validation

- **Protected Production Mapping (`mappings.v1.json`):** `0` entries; preserved unmodified.
- **Corpus Entry-to-Chunk Mapping (`docs/BSA_FINAL_MAPPING_COVERAGE_MATRIX.csv`):**
  - `172` unique `entry_id` values (`BSA_CL_1`–`170`, `SCHEDULE_PART_A`, `SCHEDULE_PART_B`).
  - `184` unique `chunk_id` values (`163` `1:1` + `9` multi-chunk entries spanning `21` chunks, `12` continuation chunks).
  - `0` duplicate mappings, `0` missing mappings, `0` invalid references.
- **Resolver Safeguards:** `MappingTableFile` in `backend/src/statutory_resolver/schemas.py` rejects invalid/unverified mappings; synthetic mappings remain isolated.
