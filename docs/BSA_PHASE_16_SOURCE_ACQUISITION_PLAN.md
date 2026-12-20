# VerdictReason — Phase 16: External Source Acquisition Plan

**Status:** `AWAITING_EXTERNAL_NETWORK_OPERATOR_ACTION` (`UNVERIFIED` post-`2025-10-06`)

- **Failure Diagnosis (Verified):**
  - Sandbox environment: DNS/network isolated (`URLError [Errno 11001] getaddrinfo failed`).
  - Non-sandboxed automated clients: `indiacode.nic.in/handle/123456789/21494` renders an Angular SPA shell; `upload.indiacode.nic.in` timed out (`WinError 10060`); `egazette.gov.in` failed standard TLS verification (`SSL: CERTIFICATE_VERIFY_FAILED`).
- **Required External Operator Action (Interactive Browser on Networked Workstation):**
  1. Open `https://www.indiacode.nic.in/handle/123456789/21494` -> download latest consolidated BSA PDF (`Act No. 47 of 2023`).
  2. Open `https://egazette.gov.in/` -> search `"Bharatiya Sakshya Adhiniyam"` / `"47 of 2023"` for any amending Act or corrigendum after `2025-10-06`.
  3. Open `https://www.mha.gov.in/` -> download standalone `S.O. 849(E)` (`2024-02-23`, effective `2024-07-01`).
  4. Save original PDFs into `backend/data/raw/bsa/incoming/`, compute SHA-256 hashes, record in `BSA_PHASE_16_DOCUMENT_INTAKE_REGISTER.csv`, and diff against `a2023-47.pdf` (`as_on_2025-10-06`).
