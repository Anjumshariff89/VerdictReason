# Phase 3C.5 — Interactive Official BSA Source Acquisition Workflow

- **Latest Verified Baseline Date:** `2025-10-06` (`backend/data/raw/bsa/a2023-47.pdf`, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`)
- **Automated Live Fetch Status:** Blocked (India Code returns a `6,818`-byte Angular SPA shell; `egazette.gov.in` fails TLS certificate verification).

## Interactive Browser Acquisition Steps (No Security/TLS Bypass)
1. **India Code Consolidated BSA:** Open `https://www.indiacode.nic.in/handle/123456789/21494` in an interactive browser, download the latest consolidated PDF for *Act No. 47 of 2023*, and save alongside a metadata record.
2. **Original Act & Gazette Notifications (`egazette.gov.in`):** Search `https://egazette.gov.in/` for *Bharatiya Sakshya Adhiniyam, 2023* (`Act No. 47 of 2023`), any post-`2025-10-06` amending Acts, and corrigenda.
3. **MHA Commencement Notification:** Download and archive `S.O. 849(E)` (`2024-02-23`, effective `2024-07-01`) from `https://www.mha.gov.in/` or eGazette.
4. **Metadata Capture Per File:** Record `official_title`, `issuing_authority`, `official_url`, `publication_date`, `effective_date`, `acquisition_date`, `local_file_path`, `sha256`, `document_type`, and `verification_status`.
