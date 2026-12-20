# VerdictReason — BSA Authoritative Source Verification Checklist

**Audit Baseline Reference:** Previous reported execution (`2026-12-20`)  
**Baseline Consolidation Date:** `2025-10-06` (`a2023-47.pdf`, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`)  
**Current Statutory Currency Status:** `currency_unconfirmed` (after `2025-10-06`)  
**Production Status:** `BSA STATUS: NOT_PRODUCTION_READY`

---

## 1. Official Source Verification Workflow

To upgrade statutory currency from `currency_unconfirmed` to a verified state, a qualified human reviewer must inspect authoritative Government of India primary sources covering `2025-10-06` through the actual date of verification:

1. **India Code (`indiacode.nic.in`)** — Official legislation repository.
2. **eGazette of India (`egazette.gov.in`)** — Official Gazette publications for amending Acts, corrigenda, and statutory notifications.
3. **Ministry of Home Affairs (`mha.gov.in`)** & **Ministry of Law and Justice / Legislative Department (`legislative.gov.in`)** — Commencement notifications and official government publications where authority is established.

**Strict Evidentiary Rules:**
- Comparative police portals (e.g., NCRB Sankalan / Delhi Police pages), unofficial legal websites, blogs, search snippets, or secondary databases are **not** authoritative proof of statutory currency.
- Secondary sources may only be used to identify candidate documents for subsequent official-source verification.
- A webpage upload/update date is **not** automatically an Act amendment date; distinguish publication date from commencement/effective date.
- A search returning no results is **not** proof that no amendment or notification exists.
- Any inaccessible official endpoint must be recorded as `UNVERIFIED`.
- Cross-references to BSA in unrelated rules (e.g., `G.S.R. 1017(E)` Insurance Rules, `Patents (Amendment) Rules, 2025`) must be distinguished from direct amendments to BSA operative text.

---

## 2. Source-by-Source Verification Checklist (`2025-10-06` to Present)

| Check ID | Verification Category | Target URL / Identifier | Previous Reported Automated Status | Required Human Verification Action |
| :--- | :--- | :--- | :--- | :--- |
| `SRC-CHK-01` | **India Code Consolidated Act** | `https://www.indiacode.nic.in/handle/123456789/21494` & bitstream `.../20063/1/aa202347.pdf` | `UNVERIFIED` (India Code returned an Angular SPA shell; `upload.indiacode.nic.in` timed out `WinError 10060`) | Open in interactive browser, download latest consolidated BSA PDF, compute SHA-256, and compare against `a2023-47.pdf` (`as_on_2025-10-06`). |
| `SRC-CHK-02` | **eGazette Amending Acts** | `https://egazette.gov.in/` (Search: `"Bharatiya Sakshya Adhiniyam"`, `"47 of 2023"`, `2025-10-06` to present) | `UNVERIFIED` (eGazette encountered TLS verification failure `SSL: CERTIFICATE_VERIFY_FAILED`) | Search eGazette in browser for any Parliament Act or Ordinance amending Act No. 47 of 2023 after `2025-10-06`. |
| `SRC-CHK-03` | **eGazette Corrigenda & Official Corrections** | `https://egazette.gov.in/` (Corrigenda to Act No. 47 of 2023) | `UNVERIFIED` (TLS verification failure) | Verify whether any official Gazette corrigendum or correction affects Section 143(2) (`examination-in-chief`) or any other provision. |
| `SRC-CHK-04` | **Commencement Notification** | `S.O. 849(E)` dated `2024-02-23` (effective `2024-07-01`), `https://www.mha.gov.in/` | `UNVERIFIED` / `PARTIAL` (`S.O. 849(E)` standalone PDF was not locally archived) | Download and archive official `S.O. 849(E)` PDF with SHA-256; confirm no subsequent partial/revised commencement notification exists. |
| `SRC-CHK-05` | **Official Publications & Notifications After `2025-10-06`** | e.g., `G.S.R. 1017(E)` (`2026-11-30`), `https://egazette.gov.in/WriteReadData/2026/278306.pdf` | `UNVERIFIED` (TLS verification failure; classified as non-BSA rule cross-reference in Phase 3C.15) | Confirm `G.S.R. 1017(E)` and any other post-`2025-10-06` notifications do not amend BSA operative text. |

---

## 3. Required Evidence Fields (Per Source Inspected)

For every relevant source, record (never invent missing values):

- **Source Name:** `<Portal / Gazette / Ministry>`
- **Issuing Authority:** `<Parliament / Ministry / Department>`
- **Document Title:** `<Exact title from official PDF/Gazette>`
- **Document Number / Identifier:** `<Act No. / S.O. / G.S.R. / Notification No.>`
- **Publication Date:** `<YYYY-MM-DD>`
- **Commencement / Effective Date:** `<YYYY-MM-DD or N/A>`
- **Official URL:** `<Exact URL>`
- **Retrieval Date:** `<YYYY-MM-DD>`
- **Retrieval Outcome:** `<Downloaded PDF | Browser Verified | UNVERIFIED (reason) | NOT FOUND IN SOURCES CHECKED>`
- **Relevant Section or Page:** `<All | Specific sections/pages>`
- **Document Hash (if actually retrieved and hashed):** `<64-char lowercase hex>`
- **Relevance to BSA Statutory Currency:** `<Direct amendment | Corrigendum | Commencement | Cross-reference only>`
- **Verification Outcome:** `<Verified | UNVERIFIED>`
- **Reviewer Comments:** `<Qualified legal reviewer notes>`

---

## 4. Previously Reported Source Retrieval Limitations

1. **India Code returned an SPA shell:** `https://www.indiacode.nic.in/handle/123456789/21494` returned a `6,818`-byte Angular SPA HTML shell to non-browser HTTP clients.
2. **Upload subdomain timed out:** `https://upload.indiacode.nic.in/view-casepdf?id=AC_CEN_5_23_00049_2023-47_1719292804654&type=act` timed out (`WinError 10060`) during automated acquisition.
3. **eGazette encountered TLS verification failure:** `https://egazette.gov.in/` failed standard TLS certificate verification (`SSL: CERTIFICATE_VERIFY_FAILED`).
4. **`S.O. 849(E)` standalone PDF not locally archived:** Commencement notification `S.O. 849(E)` is indexed in `BSA_OFFICIAL_SOURCE_REGISTER.json`, but its standalone PDF is not stored locally.
5. **No newly staged upstream files:** `backend/data/raw/bsa/incoming/` contains `0` staged official files.

---

## 5. Currency Confirmation Requirements

Statutory currency **cannot** be confirmed solely through successful backend tests, existing corpus hashes, existing statutory text, a search returning no results, documentation completion, or technical validation.

Currency confirmation requires authoritative evidence and qualified human legal review:
1. Interactive browser retrieval from `indiacode.nic.in` and `egazette.gov.in` completes without unresolved endpoint failures.
2. Downloaded official PDF(s) are archived with SHA-256 hashes in `backend/data/raw/bsa/incoming/` (without overwriting `a2023-47.pdf`).
3. Any textual differences against `a2023-47.pdf` (`as_on_2025-10-06`) are diffed, logged in `BSA_DISCREPANCY_REGISTER.json`, and adjudicated by a qualified human legal reviewer.
