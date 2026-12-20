# VerdictReason — `BSA-DISC-001` Root Cause Analysis

- **Discrepancy ID:** `BSA-DISC-001`
- **Affected Entry & Chunk:** `BSA_CL_143` (Section `143(2)`, Page `46`), `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`
- **Category:** `incorrect_punctuation` / `data_transformation` (line-wrap hyphenation normalization)
- **Root Cause:** Raw PDF Page `46` (`a2023-47.pdf` / `a2023-47.operative.txt`) contains the line-wrapped string `"...testified on his examination -in-\nchief."`, which was normalized to `"...testified on his examination-in-chief."` during Phase 3C.2A.6 offline extraction.
- **Current Status:** `awaiting_legal_confirmation` (`resolved: false`).
