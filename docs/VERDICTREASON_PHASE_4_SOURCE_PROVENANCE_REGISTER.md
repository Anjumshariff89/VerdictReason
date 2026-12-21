# VerdictReason — Phase 4 Authoritative Source Provenance Register

**Audit Date:** `2026-12-20`
**Overall Currency Status:** `CURRENCY_UNVERIFIED` (post-`2025-10-06`)
**Legal Verification Status:** `PENDING_HUMAN_REVIEW`

| Source ID | Document Title | Issuing Authority | Official URL | Pub. / Doc Date | Retrieval Date | Type | SHA-256 | Provenance / Suitability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `BSA-SRC-001` | The Bharatiya Sakshya Adhiniyam, 2023 (Act No. 47 of 2023, As on 6th October, 2025) | Parliament of India / Ministry of Law & Justice (India Code) | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` | `2023-12-25` / As on `2025-10-06` | `2026-12-19` | Consolidated Text (`54` pages, `backend/data/raw/bsa/a2023-47.pdf`) | `554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5` | Local official PDF verified; suitable as `2025-10-06` baseline; post-`2025-10-06` currency unconfirmed |
| `BSA-SRC-002` | Commencement Notification S.O. 849(E) (effective `2024-07-01`) | Ministry of Home Affairs (Judicial Cell-I) | `https://www.mha.gov.in/` | `2024-02-23` (eff. `2024-07-01`) | `Not downloaded via BSA-SRC-002` | Commencement Notification | `N/A` (`icoming/BSA_Commencement_Notification_SO849E.pdf` hash: `FDE9E9722EB4C01375525C2A30442903371913F4199B8CEF1D031535D88228E7` — `UNAUTHENTICATED` origin) | Commencement date verified; `icoming/` PDF lacks download provenance manifest |
| `BSA-SRC-003` | India Code Portal & Bitstream Endpoint (Act 47 of 2023) | India Code (NIC / Legislative Dept.) | `https://www.indiacode.nic.in/handle/123456789/21494` | `N/A` | `2026-12-20` | Consolidated Text Portal | `FF3CC0F5714A9F409D7CA854D87E4878DCFADA1ED3F05FFA7B21F64F74FA4A6C` (HTML SPA shell) | `ACCESS_UNAVAILABLE` for automated PDF download (returns Angular SPA shell) |
| `BSA-SRC-004` | Official Gazette of India (eGazette Portal) | Dept. of Publication, Govt. of India | `https://egazette.gov.in/` | `N/A` | `2026-12-20` | Amendment / Corrigendum Portal | `N/A` | `ACCESS_UNAVAILABLE` for automated fetch (TLS verification failure) |
| `BSA-SRC-005` | Original Gazette PDF (`icoming/BSA_2023_Original_Gazette.pdf`) | Gazette of India (staged locally) | `Unrecorded` | `2023-12-25` (47 pages) | `Pre-Phase 4` | Original Enactment | `31EE68EA57B5303BF6697B5D8CB2004B9EB9180D7E9CBCBBDBF5BCCAB7CDA5C1` | `SOURCE_PROVENANCE_UNVERIFIED` (needs human provenance manifest) |
| `BSA-SRC-006` | `icoming/THE BHARATIYA SAKSHYA ADHINIYAM, 2023.pdf` | Unrecorded | `Unrecorded` | `Unrecorded` | `Pre-Phase 4` | Unclassified PDF | `100C6173FC451D9099274D53BF73B6384BAC8AC02EA1971F6E18BBEF94979A60` | `SOURCE_PROVENANCE_UNVERIFIED` (do not use for verification until authenticated) |
