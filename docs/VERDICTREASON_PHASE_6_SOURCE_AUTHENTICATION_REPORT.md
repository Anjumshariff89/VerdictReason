# VerdictReason — Phase 6 Official BSA Source Authentication Report

**Report Date:** `2026-12-20`
**Status Markers:**
- `TECHNICAL_FREEZE_APPROVED`
- `LEGAL_REVIEW_PENDING`
- `MIGRATION_NOT_DEPLOYED`
- `PRODUCTION_NOT_READY`

---

## 1. Supplied Document Inspection (`backend/data/raw/bsa/intake_phase_4_3/a2023-47.pdf`)
- **Filename:** `a2023-47.pdf` (`642,831` bytes, `54` pages)
- **SHA-256:** `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
- **PDF Metadata:** `/Author: Lenovo`, `/Creator: Microsoft® Word 2021`, `/CreationDate: D:20251107125157+05'30'`, `/Producer: Microsoft® Word 2021`
- **Document Header & Version:** `The Bharatiya Sakshya Adhiniyam, 2023 (ACT NO. 47 OF 2023) [As on the 6th October, 2025] IndiaCode`
- **14-Field Provenance Manifest:** Created at `backend/data/raw/bsa/intake_phase_4_3/a2023-47.pdf.manifest.json` (`document_id: "BSA-INTAKE-2025-10-06-ACT47"`, `authentication_status: "OFFICIAL_SOURCE_PROVENANCE_INCOMPLETE"`, `reviewer_verification_status: "PENDING_HUMAN_REVIEW"`).
- **Intake Validator (`validate_bsa_intake.py`):** Exited `0` -> `status: "PASS"`, `pdf_count: 1`, `missing_fields: []`, `mismatches: []`, `intake_status: "READY_FOR_PROVENANCE_REVIEW"`.

## 2. Corpus Comparison & Post-`2025-10-06` Currency Finding
- **Byte-for-Byte Comparison vs. Baseline (`backend/data/raw/bsa/a2023-47.pdf`):** Exact SHA-256 match (`554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`, `642,831` bytes, `54` pages).
- **Comparison Against `172` Entries / `184` Chunks:** `171` exact matches, `1` existing formatting/line-wrap discrepancy (`BSA-DISC-001`, Section `143(2)`, `sec_143__part_0`, page `46`), `0` new amendments, `0` new omissions, `0` new discrepancies.
- **Post-`2025-10-06` Statutory Currency:** **Remains `CURRENCY_UNVERIFIED`** (`ACCESS_BLOCKED` for live eGazette/India Code portals, and the newly supplied PDF is the same `As on the 6th October, 2025` consolidation rather than a newer post-`2025-10-06` edition).
- **`BSA-DISC-001` Status:** Remains **`OPEN_PENDING_AUTHORITATIVE_OR_LEGAL_EVIDENCE`** (`resolved: false`).

## 3. Verification & Integrity Results
- **Backend Pytest Suite:** `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` -> **`204 passed, 1 failed in 110.21s`** (exit code `1`).
  - *Exact failure:* `tests/test_phase4_3_intake.py::test_default_phase4_3_intake_dir_exists_and_is_empty` failed because `intake_phase_4_3/` now contains the supplied `a2023-47.pdf` + manifest (`status == "PASS"` instead of `"EMPTY_AWAITING_SOURCES"`). Test left untouched to preserve technical freeze.
- **Git Diff Check:** `git diff --check` exited `0`.
- **Protected SHA-256 Hashes (all `MATCH`, unchanged):**
  - `backend/src/bsa_review.py`: `C243409F719A38BA39F00A0A11E49D750CB48364F7A00A0152A1BB8FFF3F98A3`
  - `backend/data/raw/bsa/a2023-47.pdf`: `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1FB13E4C24C047C81C51D2FA62CACF7B201127DE7679916FE33ABA1C3B5146D9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8F7DB018C99E71E2FBB116AE53479FC042C7E74E85ED975458C21F8B4E14715F`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4E9B58C853839731FD210D9637A0780E70E762D36B3FAC152CC037505E756DF3`
  - `backend/sql/bsa_corpus_proposed.sql`: `580CDB43800A8F450841056E41D43EF5C6131BB3D1F1C3B051E30032C434D5C4`
