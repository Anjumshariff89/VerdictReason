# VerdictReason Phase 3C.8A — Official Source Acquisition Checklist (Browser-First)

> **Currency Notice:** Current statutory currency after `2025-10-06` remains **`currency_unconfirmed`** until official files are manually downloaded and examined. Automated fetches to India Code returned an Angular SPA shell and `egazette.gov.in` failed TLS verification (`CERTIFICATE_VERIFY_FAILED`).

---

## 1. Manual Browser Acquisition Checklist
1. **India Code Consolidated BSA (`Act No. 47 of 2023`):**
   - Open `https://www.indiacode.nic.in/handle/123456789/21494` in an interactive browser.
   - Check the consolidation date ("As on ...") and download the latest official consolidated BSA PDF.
2. **eGazette of India (`https://egazette.gov.in/`):**
   - Search Extraordinary/Ordinary Gazettes from `2025-10-06` onward for *Bharatiya Sakshya Adhiniyam, 2023* (`Act No. 47 of 2023`).
   - Download any amending Acts, corrigenda, or statutory notifications.
3. **MHA Commencement Notification (`S.O. 849(E)`):**
   - Download the standalone Gazette PDF for `S.O. 849(E)` dated `2024-02-23` (effective `2024-07-01`) for archival completeness.

## 2. Required Metadata Schema Per Downloaded File
For every downloaded document, record in a new source register entry (never overwriting `a2023-47.pdf`):
- `official_title`
- `issuing_authority`
- `publication_date` (ISO `YYYY-MM-DD`)
- `url` (exact official URL)
- `download_date` (ISO `YYYY-MM-DD`)
- `sha256_hash` (64-char lowercase hex computed from downloaded bytes)
- `local_file_path`
