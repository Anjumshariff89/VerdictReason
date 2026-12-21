# VerdictReason — `BSA-DISC-001` Adjudication Handoff

**Status:** **`PENDING_HUMAN_REVIEW`** (`OPEN_PENDING_AUTHORITATIVE_OR_LEGAL_EVIDENCE`, `resolved: false`)

- **Disputed Provision:** Section `143(2)` (`BSA_CL_143`, Page `46` of `a2023-47.pdf`), chunk `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`.
- **Factual Comparison:**
  - `a2023-47.pdf` Page `46` raw line-wrap: `"...testified on his examination -in-\nchief."`
  - `sec_143__part_0` normalized text: `"...testified on his examination-in-chief."` (while retaining space-before-hyphen formatting artifacts `"examined -in-chief"`, `"examination -in-chief"`, `"cross -examination"`).
  - `BSA_2023_Original_Gazette.pdf` Page `40`: `"his examination-in-chief."` (exact textual match to normalized `sec_143__part_0` wording).
- **Runtime Gate Enforcement:** `is_passage_verified()`, `filter_verified_statutory_results()`, and `lookup_verified_bsa_section("143")` block `BSA_CL_143` until adjudicated via `adjudicate_section_143_discrepancy()` with qualified reviewer identity, date, authoritative source, and `resolved=True`.
