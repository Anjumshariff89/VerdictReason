# Phase 3C.7 — External Source Dependency Register

- **Latest Verified Baseline Date:** `2025-10-06` (`backend/data/raw/bsa/a2023-47.pdf`, SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`)
- **Post-`2025-10-06` Currency Status:** **`currency_unconfirmed`** (do not claim statutory currency).

| Dependency | Technical Blocker | Required Manual Steps | Verification Requirements |
| :--- | :--- | :--- | :--- |
| **India Code Consolidated BSA** (`handle/123456789/21494`) | Automated HTTP fetch returns a `6,818`-byte Angular SPA HTML shell (`ff3cc0f5...`) | Open URL in an interactive browser; download latest consolidated BSA PDF for Act 47 of 2023 | Compute SHA-256; compare section-by-section against `2025-10-06` PDF for amendments/omissions |
| **Official Gazette (`egazette.gov.in`)** | Automated HTTP fetch fails standard TLS verification (`CERTIFICATE_VERIFY_FAILED`) | Search `egazette.gov.in` in a standard browser for BSA amending Acts, corrigenda, and `S.O. 849(E)` | Record notification number, issuing authority, publication/effective dates, URL, and SHA-256 |
