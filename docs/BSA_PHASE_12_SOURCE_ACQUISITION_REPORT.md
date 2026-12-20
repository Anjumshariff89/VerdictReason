# VerdictReason — Phase 12: Official Source Acquisition Report

**Execution Timestamp:** `2026-12-20T17:14:17+05:30`  
**Status:** `BLOCKED` (`UNVERIFIED` / `SOURCE_UNAVAILABLE`)

- **Local Verified Baseline (`BSA-SRC-001`):** `backend/data/raw/bsa/a2023-47.pdf` (`as_on_2025-10-06`, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`).
- **Live Endpoint Probe (This Session):** `indiacode.nic.in`, `egazette.gov.in`, and `mha.gov.in` returned `URLError [Errno 11001] getaddrinfo failed` inside the sandboxed environment (combined with previously recorded SPA shell, `upload.indiacode.nic.in` timeout, and eGazette TLS failure).
- **Conclusion:** Post-`2025-10-06` statutory currency remains `UNVERIFIED` (`0 / 172` entries confirmed current).
