# VerdictReason Phase 3C.3.3 — BSA Legal Verification Handoff

> **Status:** All `172` checklist entries and `184` chunks remain `pending_review` (`reviewer_sign_off: false`). Post-`2025-10-06` amendment currency is `currency_unconfirmed`. The BSA corpus is **NOT legally verified** and **NOT production-ready**.

---

## 1. Evidence Inventory & Consistency Check

| Artifact | Purpose | Consistency Status |
| :--- | :--- | :--- |
| `docs/BSA_CORPUS_INVENTORY.md` | `172` checklist entries / `184` chunks inventory & 1-to-many split (`9` sections) | Consistent |
| `docs/BSA_SOURCE_VERIFICATION_REPORT.md` | Offline PDF comparison (`171` `verified_match`, `1` `text_mismatch`) | Consistent |
| `docs/BSA_PHASE_3C_3_1_INDEPENDENT_AUDIT.md` | Independent read-only currency & `BSA-DISC-001` audit | Consistent |
| `docs/BSA_PHASE_3C_3_2_VERSION_COMPARISON.md` | `44/44` operative PDF pages vs. `operative.txt` (`0` substantive diffs) | Consistent |
| `backend/data/processed/bsa_offline/BSA_OFFICIAL_SOURCE_REGISTER.json` | Source registry (`BSA-SRC-001`..`BSA-SRC-004`) | Consistent |
| `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json` | `1` discrepancy (`BSA-DISC-001`, `awaiting_legal_confirmation`, `resolved: false`) | Consistent |
| `backend/data/processed/bsa_offline/BSA_HUMAN_REVIEW_STATUS.json` | `172` validated `HumanReviewRecord`s (`pending_review`) | Consistent |
| `docs/BSA_HUMAN_LEGAL_REVIEW_GUIDE.md` | Reviewer step-by-step guide | Consistent |
| `backend/data/processed/bsa_offline/BSA_HUMAN_REVIEW_MATRIX.json` | Consolidated `172`-entry handoff matrix (`184` chunk mappings) | Generated in Phase 3C.3.3 |

**Missing evidence identified:**
1. Direct live download of consolidated BSA text after `2025-10-06` from India Code / eGazette.
2. Standalone downloaded Gazette PDF for MHA Commencement Notification `S.O. 849(E)` (`2024-02-23`).
3. Qualified human legal sign-off for all `172` entries (`BSA-DISC-001` included).

---

## 2. Dedicated Review Package — Section 143 (`BSA-DISC-001`)

- **Discrepancy ID:** `BSA-DISC-001`
- **Checklist ID / Chunk ID:** `BSA_CL_143` / `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`
- **PDF Page Reference:** Page `46` (`backend/data/raw/bsa/a2023-47.pdf`)
- **Source SHA-256:** `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
- **Original PDF & Extracted Operative Text (`a2023-47.operative.txt`):**
  `"...to which the witness testified on his examination -in-\nchief."`
- **Processed Chunk Text (`sec_143__part_0`):**
  `"...to which the witness testified on his examination-in-chief."`
- **Normalization Explanation:** Phase 3C.2A.6 joined the PDF line-break split `examination -in-\nchief` → `examination-in-chief` while preserving `examined -in-chief`, `cross-examination`, `re-examined`, and `re -examination` elsewhere in Section 143.
- **Why Human Confirmation Is Required:** Automated normalization must not be treated as legal approval; a qualified reviewer must confirm against the official Gazette text that `examination-in-chief` preserves exact statutory wording.
- **Current Status:** `awaiting_legal_confirmation` (`resolved: false`).
- **Suggested Review Decision Fields (for `resolve_discrepancy()`):**
  - `resolution_notes`: e.g., `"Confirmed against official Gazette / India Code PDF p.46 that 'examination-in-chief' is exact."`
  - `resolved_by_role`: Qualified reviewer role/identity
  - `resolved_date`: ISO `YYYY-MM-DD`

---

## 3. Legal Source Acquisition Handoff & Access Limitations

- **Local Official PDF (`BSA-SRC-001`):** `backend/data/raw/bsa/a2023-47.pdf` (marked *"As on 6th October, 2025"*).
- **MHA Commencement Notification (`BSA-SRC-002`):** `S.O. 849(E)` dated `2024-02-23`, effective `2024-07-01` (standalone PDF not yet downloaded).
- **India Code Live Endpoints (`BSA-SRC-003`):** `https://www.indiacode.nic.in/handle/123456789/21494` and `/bitstream/123456789/20063/1/aa202347.pdf` returned a `6,818`-byte Angular SPA HTML shell (`ff3cc0f5714a9f409d7ca854d87e4878dcfada1ed3f05ffa7b21f64f74fa4a6c`) to automated HTTP fetch.
- **eGazette (`BSA-SRC-004`):** `https://egazette.gov.in/` failed standard TLS certificate verification (`CERTIFICATE_VERIFY_FAILED`).

### Qualified Reviewer Source-Acquisition Checklist
1. Open `https://www.indiacode.nic.in/handle/123456789/21494` in a standard interactive browser (without bypassing any security controls) and download the latest consolidated BSA PDF.
2. Search `https://egazette.gov.in/` for any Act, Amendment, or Corrigendum referencing *Bharatiya Sakshya Adhiniyam, 2023* (`Act No. 47 of 2023`) published after `2025-10-06`.
3. Download and archive MHA Notification `S.O. 849(E)` (`2024-02-23`).
4. Record for every obtained file: official title, issuing authority, notification number, publication/effective date, URL, and SHA-256 hash.
