# VerdictReason — Phase 4.1 Official Source Authentication Report

**Audit Date:** `2026-12-20`
**Result:** `0` newly authenticated post-Phase-4 sources supplied on disk; `1` baseline PDF with incomplete post-`2025-10-06` currency; `3` staged PDFs unverified.

---

## 1. Inspected Source Files (`backend/data/raw/bsa/`)
| Filename | Authority (Claimed / Metadata) | Official URL | Pub. / Doc Date | Retrieval Date | Type | Pages | SHA-256 | Provenance Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| `a2023-47.pdf` | Parliament of India / India Code | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` | `2023-12-25` (As on `2025-10-06`) | `2026-12-19` | Consolidated Text | `54` | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` | `OFFICIAL_SOURCE_PROVENANCE_INCOMPLETE` (post-`2025-10-06` currency unconfirmed) |
| `icoming/BSA_2023_Original_Gazette.pdf` | Unrecorded locally | Unrecorded | Unrecorded (`2023-12-25` enactment) | Unrecorded | Original Gazette PDF (staged) | `47` | `31ee68ea57b5303bf6697b5d8cb2004b9eb9180d7e9cbcbbdbf5bccab7cda5c1` | `SOURCE_PROVENANCE_UNVERIFIED` |
| `icoming/BSA_Commencement_Notification_SO849E.pdf` | Unrecorded locally | Unrecorded | Unrecorded (`2024-02-23` S.O. 849(E)) | Unrecorded | Commencement Notification (staged) | `2` | `fde9e9722eb4c01375525c2a30442903371913f4199b8cef1d031535d88228e7` | `SOURCE_PROVENANCE_UNVERIFIED` |
| `icoming/THE BHARATIYA SAKSHYA ADHINIYAM, 2023.pdf` | Unrecorded locally | Unrecorded | Unrecorded | Unrecorded | Unclassified PDF (staged) | `47` | `100c6173fc451d9099274d53bf73b6384bac8ac02ea1971f6e18bbef94979a60` | `SOURCE_PROVENANCE_UNVERIFIED` |

## 2. Missing-Source Checklist (Source-Dependent Comparisons Stopped)
- [ ] Current post-`2025-10-06` India Code consolidated BSA PDF (downloaded from `https://www.indiacode.nic.in/handle/123456789/21494` with URL, retrieval date, and SHA-256).
- [ ] eGazette (`https://egazette.gov.in/`) search confirmation and any post-`2025-10-06` amendment/corrigendum PDFs.
- [ ] Download provenance manifests for all `3` PDFs in `backend/data/raw/bsa/icoming/`.
