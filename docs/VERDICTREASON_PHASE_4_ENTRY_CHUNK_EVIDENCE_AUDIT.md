# VerdictReason — Phase 4 Entry-Level & Chunk-Level Evidence Audit

**Audit Date:** `2026-12-20`
**Machine-Readable Inventory:** `backend/data/processed/bsa_phase4/entry_chunk_evidence_audit.json`

---

## 1. Verified Corpus Counts (Independently Checked on Disk)
- **Statutory / Schedule Entries (`BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`):** `172` (`172` unique `entry_id`s; `0` missing/duplicate IDs).
- **Corpus Chunks (`bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`):** `184` (`184` unique `chunk_id`s; `0` missing/duplicate IDs).
- **Page-Anchor Completeness:** `184 / 184` chunks have non-null `page_start` and `page_end`.
- **Source Hash Completeness:** `184 / 184` chunks carry valid 64-hex SHA-256 (`554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`).
- **Discrepancy Register (`BSA_DISCREPANCY_REGISTER.json`):** `1` open discrepancy (`BSA-DISC-001`, Section `143(2)`).
- **Cross-Statute Mappings (`mappings.v1.json` / `MAPPING_APPROVAL_REGISTER.json`):** `0` entries / `0` approved.

## 2. Entry & Chunk Status Breakdown
| Audit Category | Entries (`172`) | Chunks (`184`) | Notes |
| :--- | :---: | :---: | :--- |
| `VERIFIED_SOURCE_MATCH_PENDING_LEGAL_APPROVAL` (Text vs. `2025-10-06` PDF) | `171` | `183` | Automated comparison matched `2025-10-06` PDF; NOT legally approved. |
| `TEXT_EXTRACTION_ISSUE` (`BSA-DISC-001`) | `1` (`BSA_CL_143`) | `1` (`...__sec_143__part_0`) | PDF line-wrap `'examination -in-\nchief'` normalized to `'examination-in-chief'`. |
| `CURRENCY_UNVERIFIED` (Post-`2025-10-06`) | `172` | `184` | Live India Code/eGazette PDF confirmation pending. |
| `PENDING_HUMAN_REVIEW` | `172` | `184` | `0 / 172` entries and `0 / 184` chunks have qualified human sign-off. |
