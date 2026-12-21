# VerdictReason — Phase 4.1 Corpus Comparison Report

**Audit Date:** `2026-12-20`
**Comparison Scope:** `172` entries / `184` chunks vs. `a2023-47.pdf` (`as_on_2025-10-06`) only. Post-`2025-10-06` comparison **STOPPED** (no newly authenticated post-`2025-10-06` source supplied).

---

## 1. Baseline Comparison Summary
- **Entries Compared vs. `2025-10-06` Baseline:** `172 / 172` (`171` exact text matches; `1` formatting/line-wrap discrepancy `BSA-DISC-001` on `BSA_CL_143`).
- **Chunks Compared vs. `2025-10-06` Baseline:** `184 / 184` (`183` exact matches; `1` discrepancy `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`).
- **Legal Approval Status:** `0 / 172` entries and `0 / 184` chunks legally approved (`PENDING_HUMAN_REVIEW`).

## 2. `BSA-DISC-001` (Section 143(2)) Re-Examination
- **Baseline PDF (`a2023-47.pdf`, page `46`):** `...testified on his examination -in-\nchief.`
- **Processed Corpus (`sec_143__part_0`):** `...testified on his examination-in-chief.`
- **Staged Original Gazette (`icoming/BSA_2023_Original_Gazette.pdf`, `47` pages):** `SOURCE_PROVENANCE_UNVERIFIED`; native `pypdf` text extraction yielded no text match for Section 143 (requires visual inspection of printed Gazette page).
- **Status:** `OPEN_PENDING_AUTHORITATIVE_OR_LEGAL_EVIDENCE` (cannot be closed without authenticated source inspection and qualified human approval).
