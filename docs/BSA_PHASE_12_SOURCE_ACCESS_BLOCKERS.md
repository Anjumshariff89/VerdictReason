# VerdictReason — Phase 12: Source Access Blockers

1. **Sandboxed Network / DNS Isolation (This Session):** `getaddrinfo failed` (`Errno 11001`) on `indiacode.nic.in`, `egazette.gov.in`, and `mha.gov.in`.
2. **India Code Automated Fetch Limitation:** `handle/123456789/21494` returns an Angular SPA shell; `upload.indiacode.nic.in` timed out (`WinError 10060`).
3. **eGazette TLS Limitation:** `egazette.gov.in` failed standard TLS verification (`SSL: CERTIFICATE_VERIFY_FAILED`).
4. **MHA `S.O. 849(E)`:** Indexed in `BSA_OFFICIAL_SOURCE_REGISTER.json`, but standalone PDF is not locally archived.
- **Required Action:** Interactive browser retrieval by an authorized reviewer/operator on a network-enabled workstation, archiving downloaded PDFs with SHA-256 into `backend/data/raw/bsa/incoming/`.
