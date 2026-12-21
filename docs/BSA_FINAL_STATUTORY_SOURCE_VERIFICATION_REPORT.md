# BSA Final Statutory Source Verification Report

**Execution Date:** `2026-12-21`
**Overall Statutory Currency Status:** `ACCESS_BLOCKED` (`NOT_VERIFIED` after `2025-10-06`)

---

## 1. Source Coverage Matrix (`2025-10-06` to `2026-12-21`)
| Evidence ID | Official Source / Local Artifact | Issuing Authority | Official URL | Pub. / Doc Date | Retrieval Date | SHA-256 | Size (B) | Pages | Status | Owner |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| `EV-SRC-001` | `backend/data/raw/bsa/a2023-47.pdf` (`As on the 6th October, 2025`) | Parliament of India / India Code | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` | `2023-12-25` (`as_on_2025-10-06`) | `2026-12-19` | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` | `642,831` | `54` | `VERIFIED_WITH_LIMITATIONS` (baseline only) | Authoritative Source Owner |
| `EV-SRC-002` | `backend/data/raw/bsa/intake_phase_4_3/a2023-47.pdf` + `.manifest.json` | India Code | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` | `2023-12-25` (`as_on_2025-10-06`) | `2026-12-19` | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` | `642,831` | `54` | `VERIFIED_WITH_LIMITATIONS` (byte-identical to `EV-SRC-001`) | Authoritative Source Owner |
| `EV-SRC-003` | `backend/data/raw/bsa/icoming/BSA_2023_Original_Gazette.pdf` | Gazette of India (via `meglaw.gov.in` mirror) | `https://meglaw.gov.in/acts/The_Bharatiya_Sakshya_Adhiniyam_No_47_of_2023.pdf` | `2023-12-25` | `2026-12-20` | `31ee68ea57b5303bf6697b5d8cb2004b9eb9180d7e9cbcbbdbf5bccab7cda5c1` | `1,218,408` | `47` | `VERIFIED_WITH_LIMITATIONS` (original 2023 Act) | Authoritative Source Owner |
| `EV-SRC-004` | `backend/data/raw/bsa/icoming/BSA_Commencement_Notification_SO849E.pdf` | Ministry of Home Affairs (unmanifested local file) | `Unrecorded` | `Unrecorded` | `Unrecorded` | `fde9e9722eb4c01375525c2a30442903371913f4199b8cef1d031535d88228e7` | `922,833` | `2` | `UNVERIFIED` | Authoritative Source Owner |
| `EV-SRC-005` | `backend/data/raw/bsa/icoming/THE BHARATIYA SAKSHYA ADHINIYAM, 2023.pdf` | Unrecorded (PDFium `2026-09-08`) | `Unrecorded` | `Unrecorded` | `Unrecorded` | `100c6173fc451d9099274d53bf73b6384bac8ac02ea1971f6e18bbef94979a60` | `682,463` | `47` | `UNVERIFIED` | Authoritative Source Owner |
| `EV-SRC-006` | Live India Code (`indiacode.gov.in`, `indiacode.nic.in`), eGazette (`egazette.gov.in`), MHA (`mha.gov.in`) | Govt. of India | `https://www.indiacode.nic.in/handle/123456789/21494`, `https://egazette.gov.in/`, `https://www.mha.gov.in/` | `2025-10-06`–`2026-12-21` | `2026-12-20` / `2026-12-21` | `N/A` | `N/A` | `N/A` | `ACCESS_BLOCKED` (`ConnectError: [Errno 11001] getaddrinfo failed`; `DevToolsActivePort` missing) | Authoritative Source Owner |

*Note: Existing directory spelling on disk is `backend/data/raw/bsa/icoming/` (`incoming/` does not exist).*
