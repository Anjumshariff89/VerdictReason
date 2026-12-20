# VerdictReason Phase 3C.14 — Live Source Acquisition Register

> **Retrieval Timestamp:** `2026-12-20T14:50:00+05:30` | **Acquisition Verdict:** **`BLOCKED`**

| Candidate Source | Issuing Authority | Official URL | Notification / Act No. | Pub / Effective Date | Download Status | SHA-256 Hash | Classification | Verification Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Baseline (2025-10-06):** *The Bharatiya Sakshya Adhiniyam, 2023* | Parliament of India / India Code | `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf` | Act No. 47 of 2023 | `2023-12-25` / `2024-07-01` | Local baseline (`2026-12-19`) | `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` | Consolidated Text (`as_on_2025-10-06`) | Verified local baseline PDF; post-`2025-10-06` currency unconfirmed |
| **Commencement Notification:** S.O. 849(E) | Ministry of Home Affairs (Judicial Cell-I) | `https://www.mha.gov.in/` | `S.O. 849(E)` | `2024-02-23` / `2024-07-01` | Not downloaded | *(Unavailable)* | Commencement Notification | Referenced via official index; standalone PDF not fetched |
| **Live India Code Portal & Bitstream** | India Code (NIC / Legislative Dept.) | `https://www.indiacode.nic.in/handle/123456789/21494` & `/bitstream/123456789/20063/1/aa202347.pdf` | Act No. 47 of 2023 | *(Unavailable)* | **Blocked** (`200 OK`, `6,818`-byte Angular SPA HTML shell) | `ff3cc0f5714a9f409d7ca854d87e4878dcfada1ed3f05ffa7b21f64f74fa4a6c` | Consolidated Text (Live) | **BLOCKED** — SPA shell only; no PDF/text retrieved |
| **Official Gazette (`egazette.gov.in`)** | Dept. of Publication, Govt. of India | `https://egazette.gov.in/` | *(Unavailable)* | *(Unavailable)* | **Blocked** (`URLError: SSL: CERTIFICATE_VERIFY_FAILED`) | *(Unavailable)* | Amendments / Corrigenda | **BLOCKED** — TLS verification failed; no bypass performed |
| **MHA Portal Root (`mha.gov.in`)** | Ministry of Home Affairs | `https://www.mha.gov.in/` | *(Portal root)* | *(N/A)* | `200 OK` (`99,773`-byte HTML homepage) | `edf486e84a7c2e3505b9d59197a1065757f9c3ab91993be72f00c7581d59682f` | Portal Homepage | Reachable; contains no downloadable post-`2025-10-06` BSA PDF |
