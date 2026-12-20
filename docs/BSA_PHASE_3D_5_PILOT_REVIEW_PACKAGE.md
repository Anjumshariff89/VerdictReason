# VerdictReason Phase 3D.5 — Controlled Human Legal Review Pilot Package

> **Pilot Scope:** `5` high-priority entries (`11` chunks) | **Status:** All `pending_review`, `sign_off: false`, `currency_unconfirmed` | **No pre-filled legal conclusions.**

## 1. `Section 2` — *Definitions* (`BSA_CL_2`)
- **Statutory & Page Reference:** BSA `2023`, Section `2` | `backend/data/raw/bsa/a2023-47.pdf`, Pages `10–12`
- **Associated Chunks:** `bsa_2023_act47__as_on_2025-10-06__sec_2__part_0`, `bsa_2023_act47__as_on_2025-10-06__sec_2__part_1`
- **Existing Mapping Information:** `mappings.v1.json` contains `0` active BSA mappings (unpopulated).
- **Questions Requiring Legal Determination:** Confirm all definitions (including `"document"` and `"electronic or digital records"`), subsection `(2)` continuation boundary, and post-`2025-10-06` currency.
- **Evidence Recording Instructions:** Use `record_entry_decision(..., "in_review")` then `"human_verified"` (only after verifying against official India Code / Gazette PDF) with non-placeholder `reviewer_identity_or_role`, non-future `review_date`, `verification_evidence` (`>= 5` chars), and `reviewer_sign_off=True`.

## 2. `Section 23` — *Confession to police officer* (`BSA_CL_23`)
- **Statutory & Page Reference:** BSA `2023`, Section `23` | Pages `19`
- **Associated Chunks:** `bsa_2023_act47__as_on_2025-10-06__sec_23__part_0`
- **Existing Mapping Information:** `0` active mappings in `mappings.v1.json`.
- **Questions Requiring Legal Determination:** Confirm proviso and explanation wording regarding custodial confession admissibility and post-`2025-10-06` currency.
- **Evidence Recording Instructions:** Inspect via `--view 23`; record official PDF page verification via `record_entry_decision()`.

## 3. `Section 39` — *Opinions of experts* (`BSA_CL_39`)
- **Statutory & Page Reference:** BSA `2023`, Section `39` | Page `24`
- **Associated Chunks:** `bsa_2023_act47__as_on_2025-10-06__sec_39__part_0`, `bsa_2023_act47__as_on_2025-10-06__sec_39__part_1`
- **Existing Mapping Information:** `0` active mappings in `mappings.v1.json`.
- **Questions Requiring Legal Determination:** Confirm subsections `(1)` and `(2)` (electronic/digital evidence examiner opinions), continuation split, and post-`2025-10-06` currency.
- **Evidence Recording Instructions:** Inspect via `--view 39`; record official source evidence via `record_entry_decision()`.

## 4. `Section 63` — *Admissibility of electronic records* (`BSA_CL_63`)
- **Statutory & Page Reference:** BSA `2023`, Section `63` | Pages `30–31`
- **Associated Chunks:** `bsa_2023_act47__as_on_2025-10-06__sec_63__part_0` .. `part_4` (`5` chunks)
- **Existing Mapping Information:** `0` active mappings in `mappings.v1.json`; cross-references Schedule Certificate Parts A & B (Pages `52–53`).
- **Questions Requiring Legal Determination:** Verify all `5` chunk boundaries (`(1)`–`(5)`), certificate cross-references (`63(4)(c)`), and post-`2025-10-06` currency.
- **Evidence Recording Instructions:** Inspect via `--view 63`; verify every chunk against Pages `30–31` and `52–53` before signing off.

## 5. `BSA-DISC-001` / `Section 143(2)` — *Order of examinations* (`BSA_CL_143`)
- **Statutory & Page Reference:** BSA `2023`, Section `143(2)` | Page `46`
- **Associated Chunks:** `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`
- **Existing Mapping Information:** `0` active mappings in `mappings.v1.json`; `BSA-DISC-001` (`incorrect_punctuation`, `awaiting_legal_confirmation`, `resolved: false`).
- **Questions Requiring Legal Determination:** Confirm whether `"examination-in-chief"` matches official Gazette text vs. raw PDF `"examination -in-\nchief"`.
- **Evidence Recording Instructions:** Inspect via `--sec143`; adjudicate `BSA-DISC-001` via `adjudicate_section_143_discrepancy()` before transitioning Section `143` to `human_verified`.
