# VerdictReason — Phase 14: Mapping Activation Plan

- **Protected Production Mapping (`backend/src/statutory_resolver/data/mappings.v1.json`):** Intentionally `0` entries (fail-closed until authoritative legal verification).
- **Consumers:** `backend/src/statutory_resolver/resolver.py`, `backend/app.py`, `backend/src/query_planner/planner.py`, `backend/src/evidence_critic/critic.py`.
- **Activation Gate:** Do not populate `mappings.v1.json` or promote `synthetic_mappings.v1.json` until qualified Indian legal reviewers sign off each IEA->BSA / IPC->BNS / CrPC->BNSS equivalence with source citations.
- **Corpus Mapping:** `172` entries -> `184` chunks (`100%` validated in `docs/BSA_FINAL_MAPPING_COVERAGE_MATRIX.csv`).
