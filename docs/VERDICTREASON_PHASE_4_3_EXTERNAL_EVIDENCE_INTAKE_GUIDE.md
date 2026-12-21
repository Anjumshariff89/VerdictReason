# VerdictReason — Phase 4.3 External Evidence Intake Guide

**Intake Directory:** `backend/data/raw/bsa/intake_phase_4_3/`
**Manifest Template:** `docs/VERDICTREASON_PHASE_4_3_PROVENANCE_MANIFEST_TEMPLATE.json`
**Intake Validator:** `backend/scripts/validate_bsa_intake.py`

---

## 1. Controlled Source Intake Procedure
1. Download official PDFs in a networked browser from India Code (`https://www.indiacode.nic.in/handle/123456789/21494`), eGazette (`https://egazette.gov.in/`), or MHA (`https://www.mha.gov.in/`).
2. Save each PDF in `backend/data/raw/bsa/intake_phase_4_3/<stored_filename>.pdf` without modifying its bytes or overwriting `a2023-47.pdf` or `icoming/`.
3. Copy `docs/VERDICTREASON_PHASE_4_3_PROVENANCE_MANIFEST_TEMPLATE.json` to `backend/data/raw/bsa/intake_phase_4_3/<stored_filename>.pdf.manifest.json` and populate all `14` required fields.
4. Run `Set-Location backend; ..\.venv\Scripts\python.exe scripts/validate_bsa_intake.py` to compute SHA-256, verify PDF page count, detect duplicates/ID conflicts, and verify manifest completeness.

## 2. Statutory Currency Comparison Workflow
When comparing newly supplied India Code consolidated texts, eGazette amendments/corrigenda, and MHA notifications against the `2025-10-06` baseline (`a2023-47.pdf`, `172` entries, `184` chunks), classify every provision into one of five categories:
- **Verified unchanged text:** Exact match between `2025-10-06` baseline and authenticated current text.
- **Verified amendments:** Official post-`2025-10-06` amendment/corrigendum identified and mapped to affected sections.
- **Formatting-only differences:** Line-wrap/hyphenation/whitespace differences without textual change.
- **Unresolved differences:** Any unconfirmed discrepancy requiring qualified legal adjudication.
- **Missing evidence:** Source or page comparison not yet authenticated (`CURRENCY_UNVERIFIED`).

## 3. `BSA-DISC-001` (Section 143(2)) Self-Contained Evidence Packet
- **Chunk ID:** `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`
- **Page Anchor & Hash:** Page `46` of `a2023-47.pdf` (`554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`)
- **Baseline PDF Wording:** `...testified on his examination -in-\nchief.`
- **Corpus Chunk Wording:** `...testified on his examination-in-chief.`
- **Provenance Status:** `OPEN_PENDING_AUTHORITATIVE_OR_LEGAL_EVIDENCE` (`resolved: false`).
- **Question Requiring Legal Adjudication:** Confirm against authenticated Gazette / current India Code PDF that `'examination-in-chief'` preserves enacted wording, and record formal resolution via `adjudicate_section_143_discrepancy()`.
