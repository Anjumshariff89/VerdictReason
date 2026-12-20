# Phase 3C.4A — BSA Source Acquisition Report

- **Acquisition Verdict:** **Partial**
- **Currency Status:** `currency_unconfirmed` (as of `2026-12-20`)
- **Register:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_4_SOURCE_REGISTER.json`

## Summary
- **Verified Local Official PDF (`BSA-SRC-001`):** `backend/data/raw/bsa/a2023-47.pdf` (India Code consolidated PDF *"As on 6th October, 2025"*, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`).
- **Commencement Notification (`BSA-SRC-002`):** MHA (Judicial Cell-I) `S.O. 849(E)` dated `2024-02-23` (effective `2024-07-01`), referenced via official index; standalone PDF not yet downloaded.
- **Automated Live Portal Failures:**
  - `https://www.indiacode.nic.in/handle/123456789/21494` & `/bitstream/123456789/20063/1/aa202347.pdf` (`BSA-SRC-003`) returned a `6,818`-byte Angular SPA shell (`ff3cc0f5714a9f409d7ca854d87e4878dcfada1ed3f05ffa7b21f64f74fa4a6c`).
  - `https://egazette.gov.in/` (`BSA-SRC-004`) failed standard TLS certificate verification (`CERTIFICATE_VERIFY_FAILED`).

## Manual Acquisition Checklist
1. Open India Code (`handle/123456789/21494`) in an interactive browser and download the current consolidated BSA PDF.
2. Search `egazette.gov.in` for any BSA amending Acts or corrigenda after `2025-10-06`.
3. Download and archive MHA Notification `S.O. 849(E)` (`2024-02-23`).
4. Record SHA-256 hashes, notification numbers, and dates without bypassing TLS or access controls.
