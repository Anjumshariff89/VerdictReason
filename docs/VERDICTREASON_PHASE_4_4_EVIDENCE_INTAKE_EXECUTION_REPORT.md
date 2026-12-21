# VerdictReason — Phase 4.4 Evidence Intake Execution Report

**Execution Date:** `2026-12-20`

## 1. `backend/data/raw/bsa/intake_phase_4_3/`
- **Command:** `Set-Location backend; ..\.venv\Scripts\python.exe scripts/validate_bsa_intake.py` (exit `0`)
- **Result:** `status: "EMPTY_AWAITING_SOURCES"`, `pdf_count: 0`, `documents: []`.

## 2. `backend/data/raw/bsa/icoming/`
- **Command:** `Set-Location backend; ..\.venv\Scripts\python.exe scripts/validate_bsa_intake.py --intake-dir data/raw/bsa/icoming` (exit `1`)
- **Result:** `status: "FAIL"`, `pdf_count: 3`, `duplicate_sha256: []`:
  - `BSA_2023_Original_Gazette.pdf`: readable, `47` pages, SHA-256 `31ee68ea57b5303bf6697b5d8cb2004b9eb9180d7e9cbcbbdbf5bccab7cda5c1`, `manifest_present: false`, `intake_status: "SOURCE_PROVENANCE_INCOMPLETE"`.
  - `BSA_Commencement_Notification_SO849E.pdf`: readable, `2` pages, SHA-256 `fde9e9722eb4c01375525c2a30442903371913f4199b8cef1d031535d88228e7`, `manifest_present: false`, `intake_status: "SOURCE_PROVENANCE_INCOMPLETE"`.
  - `THE BHARATIYA SAKSHYA ADHINIYAM, 2023.pdf`: readable, `47` pages, SHA-256 `100c6173fc451d9099274d53bf73b6384bac8ac02ea1971f6e18bbef94979a60`, `manifest_present: false`, `intake_status: "SOURCE_PROVENANCE_INCOMPLETE"`.
