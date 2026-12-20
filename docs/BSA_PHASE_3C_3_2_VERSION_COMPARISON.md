# VerdictReason Phase 3C.3.2 — Official BSA Source Acquisition & Version Comparison

> **Audit Date:** `2026-12-20` | **Offline Corpus Baseline:** `as_on_2025-10-06` (`a2023-47.pdf`) | **Legal Verification:** **NOT LEGALLY VERIFIED**

---

## 1. Source Acquisition Results

| Source ID | Official Authority & Document | URL | Acquisition Result | SHA-256 |
| :--- | :--- | :--- | :--- | :--- |
| `BSA-SRC-001` | India Code — *The Bharatiya Sakshya Adhiniyam, 2023* (As on 6th October, 2025) | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` | Verified local official PDF (`54` pages) | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` |
| `BSA-SRC-002` | MHA (Judicial Cell-I) Commencement Notification **S.O. 849(E)** (`2024-02-23`, effective `2024-07-01`) | `https://www.mha.gov.in/` | Referenced; standalone PDF not downloaded | `null` |
| `BSA-SRC-003` | Live India Code Portal (`handle/123456789/21494` & bitstream endpoint) | `https://www.indiacode.nic.in/handle/123456789/21494` | **Inaccessible to automated HTTP fetch:** returned `6,818`-byte Angular SPA HTML shell (`text/html`) | `ff3cc0f5714a9f409d7ca854d87e4878dcfada1ed3f05ffa7b21f64f74fa4a6c` |
| `BSA-SRC-004` | Official Gazette of India (`egazette.gov.in`) | `https://egazette.gov.in/` | **Inaccessible:** `URLError [SSL: CERTIFICATE_VERIFY_FAILED]` | `null` |

Full machine-readable metadata is recorded in `backend/data/processed/bsa_offline/BSA_OFFICIAL_SOURCE_REGISTER.json`.

---

## 2. Document Version Comparison (`a2023-47.pdf` vs. `a2023-47.operative.txt` vs. `chunks.jsonl`)

- **PDF-to-`operative.txt`:** Fresh `pypdf` extraction of all `44` operative pages (`Pages 10–53`) matched `a2023-47.operative.txt` **`44 / 44`** (`0` mismatched pages). Front matter (`12,007` chars) and Statement of Objects and Reasons (`2,872` chars) remain cleanly separated.
- **Sections Compared:** All **`170`** statutory sections (`1`–`170`) and both Schedule parts (`SCHEDULE_PART_A`, `SCHEDULE_PART_B`) across **`184`** chunks.
- **Substantive Legal Differences (vs. 2025-10-06 PDF):** **`0`** (no added text, deleted text, modified wording, changed section numbering, modified cross-references, changed provisos, changed explanations, or changed schedules).
- **Formatting-Only Differences:**
  1. Removal of `[PAGE N]` markers, page-header numbers, and standalone `IndiaCode` footer lines.
  2. Addition of `[Section N — <official title> (continued)]` prefix on the `12` continuation chunks and `[THE SCHEDULE — See section 63(4)(c)]` on `SCHEDULE_PART_B`.
  3. **Section 143 (`BSA-DISC-001`):** Line-wrap join `examination -in-\nchief` → `examination-in-chief`.

---

## 3. Section 143 Discrepancy (`BSA-DISC-001`)

- **Original PDF Page 46 & `a2023-47.operative.txt`:**
  `"...to which the witness testified on his examination -in-\nchief."`
- **Processed Corpus (`sec_143__part_0`):**
  `"...to which the witness testified on his examination-in-chief."`
- **Nature & Legal Significance:** Pure line-wrap normalization of a PDF line-break artifact; no substantive words or legal meaning were altered (`examined -in-chief`, `cross-examination`, `re-examined`, `re -examination` remain intact).
- **Required Human Action:** Remains `awaiting_legal_confirmation` (`resolved: false`); a qualified human reviewer must confirm against the official Gazette text and resolve via `resolve_discrepancy()`.

---

## 4. Remaining Currency Uncertainty & Human Reviewer Requirements

- Because live India Code (`BSA-SRC-003`) returned an SPA shell and `egazette.gov.in` (`BSA-SRC-004`) failed TLS verification, **post-`2025-10-06` statutory currency cannot be confirmed automatically** and remains **`currency_unconfirmed`**.
- Qualified human reviewers must directly inspect live India Code and eGazette in a browser, resolve `BSA-DISC-001`, and complete explicit sign-off via `bsa_review.transition_review_status()` for all `172` entries.

---

## 5. Five-Part Final Verdict

1. **Source acquisition completeness:** **PARTIAL** — Verified local India Code PDF (`2025-10-06`) and commencement reference `S.O. 849(E)` present; live India Code bitstream and `egazette.gov.in` inaccessible to automated HTTP fetch.
2. **Document version comparison completeness:** **COMPLETE (OFFLINE)** — `44/44` operative PDF pages and `172/172` entries (`184/184` chunks) compared against the 2025-10-06 India Code PDF (`0` substantive differences, `1` formatting normalization `BSA-DISC-001`).
3. **Statutory currency verification:** **`currency_unconfirmed`** after `2025-10-06`.
4. **Qualified human legal verification:** **NOT COMPLETED** (`172/172` `pending_review`, `0` `human_verified`).
5. **Production readiness:** **NOT PRODUCTION-READY** for BSA statutory retrieval.
