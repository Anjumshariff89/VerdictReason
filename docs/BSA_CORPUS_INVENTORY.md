# VerdictReason BSA Offline Corpus Inventory (Phase 3C.3)

> **Status:** Technical inventory complete. All `184` chunks and `172` checklist entries remain `pending_review`. The BSA corpus is **NOT legally verified** and **NOT production-ready**.

---

## 1. Inventory Summary

| Metric | Count / Value |
| :--- | :--- |
| **Source PDF** | `backend/data/raw/bsa/a2023-47.pdf` (SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`) |
| **Total JSONL Chunks** | `184` |
| **Unique Chunk IDs** | `184` (`0` duplicates) |
| **Total Checklist Entries** | `172` (`170` statutory sections `1`–`170` + `SCHEDULE_PART_A` + `SCHEDULE_PART_B`) |
| **Unique Statutory Sections in Chunks** | `172` |
| **Missing Section Identifiers** | `0` |
| **Missing Source URLs** | `0` |
| **Missing or Mismatched Source Hashes** | `0` |
| **Unmapped Chunks / Phantom Checklist Chunks** | `0` / `0` |

---

## 2. Explanation of `172` Checklist Entries vs. `184` Chunks (1-to-Many Mappings)

`163` checklist entries map **1-to-1** to a single chunk. `9` long statutory sections are split cleanly at subsection boundaries into **multiple chunks** (`+12` continuation chunks, `172 + 12 = 184`):

| Section | Chunk Count | Chunk IDs |
| :--- | :---: | :--- |
| `2` | 2 | `sec_2__part_0`, `sec_2__part_1` |
| `6` | 2 | `sec_6__part_0`, `sec_6__part_1` |
| `19` | 2 | `sec_19__part_0`, `sec_19__part_1` |
| `39` | 2 | `sec_39__part_0`, `sec_39__part_1` |
| `52` | 2 | `sec_52__part_0`, `sec_52__part_1` |
| `63` | 5 | `sec_63__part_0` .. `sec_63__part_4` |
| `119` | 2 | `sec_119__part_0`, `sec_119__part_1` |
| `132` | 2 | `sec_132__part_0`, `sec_132__part_1` |
| `141` | 2 | `sec_141__part_0`, `sec_141__part_1` |

---

## 3. Statutory Resolver & Mapping Isolation

- `backend/src/statutory_resolver/data/mappings.v1.json` remains intentionally unpopulated.
- No production retrieval (`backend/src/retriever.py`) or FastAPI route (`backend/app.py`) reads the offline BSA corpus.
