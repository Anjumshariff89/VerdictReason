# VerdictReason — BSA-DISC-001 Evidence Package (Section 143(2))

**Discrepancy ID:** `BSA-DISC-001`
**Current Status:** `OPEN_PENDING_AUTHORITATIVE_OR_LEGAL_EVIDENCE` (`resolved: false`)
**Affected Entry:** `BSA_CL_143` (Section `143(2)`)
**Affected Chunk:** `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`
**Baseline PDF Page Anchor:** Page `46` of `backend/data/raw/bsa/a2023-47.pdf` (SHA-256: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`)

---

## 1. Side-by-Side Text Comparison
| Source Artifact | Extracted Wording (Section 143(2)) |
| :--- | :--- |
| **Baseline PDF (`a2023-47.pdf`, page 46)** | `(2) The examination -in-chief and cross -examination must relate to relevant facts, but the cross-examination need not be confined to the facts to which the witness testified on his examination -in-\nchief.` |
| **Processed Chunk (`sec_143__part_0`)** | `(2) The examination -in-chief and cross -examination must relate to relevant facts, but the cross-examination need not be confined to the facts to which the witness testified on his examination-in-chief.` |
| **Staged Original Gazette PDF (`icoming/BSA_2023_Original_Gazette.pdf`, 47 pages)** | Native `pypdf` text search did not extract searchable text for Section 143 (`ACCESS_UNAVAILABLE` via text stream; requires visual inspection of printed Gazette page). |

## 2. Classification & Legal Question
- **Observed Difference:** Removal of the PDF line-wrap newline and space before `-in-` (`'examination -in-\nchief'` -> `'examination-in-chief'`) during Phase 3C.2A.6 offline extraction.
- **Unresolved Evidence:** Visual comparison against the official printed Gazette of India / latest India Code PDF.
- **Question for Qualified Legal Reviewer:** Confirm whether `'examination-in-chief'` accurately preserves the enacted statutory wording of Section `143(2)` and formally adjudicate `BSA-DISC-001` via `adjudicate_section_143_discrepancy()`.
