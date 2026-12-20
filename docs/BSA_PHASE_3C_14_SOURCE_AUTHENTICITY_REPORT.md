# VerdictReason Phase 3C.14 — Source Authenticity Report

- **Local Baseline PDF (`backend/data/raw/bsa/a2023-47.pdf`):** SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` intact (`as_on_2025-10-06`).
- **Live India Code (`indiacode.nic.in`):** Returned a `6,818`-byte Angular SPA shell (`ff3cc0f5714a9f409d7ca854d87e4878dcfada1ed3f05ffa7b21f64f74fa4a6c`) on `/`, `/handle/123456789/21494`, and `/bitstream/123456789/20063/1/aa202347.pdf`. No authentic statutory PDF was delivered.
- **Live eGazette (`egazette.gov.in`):** Failed standard TLS verification (`unable to get local issuer certificate`); TLS validation was **not** bypassed.
- **Authenticity Verdict:** No new post-`2025-10-06` authoritative statutory artifact was acquired or authenticated.
