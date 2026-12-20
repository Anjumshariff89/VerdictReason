# VerdictReason Phase 3C.14.1 — Document Classification Report

1. **Delhi Police BSA PDF (`250882_english_01042024_0.pdf`):**
   - **Webpage Listing Date vs. Document Date:** The `delhipolice.mha.gov.in/NewCriminalLaws` webpage displays `17 Oct, 2026`, which is a CMS/webpage listing date, **not** an amendment or consolidation date.
   - **Actual Document Identity:** `47`-page original enacted Gazette of India PDF (`CG-DL-E-25122023-250882`, `NO. 47 OF 2023`, `[25th December, 2023]`). Contains no `"As on ..."` consolidation watermark and no post-2023 amendment annotations.
2. **Gazette Notification `G.S.R. 1017(E)` (`278306.pdf`, `30 November 2026`):**
   - **Direct Fetch:** Blocked by `SSL: CERTIFICATE_VERIFY_FAILED` on `egazette.gov.in` (TLS not bypassed).
   - **Classification:** Subordinate rule amendment (*Insurance (Procedure for Holding Inquiry by Adjudicating Officer) Amendment Rules, 2026*) updating a cross-reference from the Indian Evidence Act, 1872 to the Bharatiya Sakshya Adhiniyam, 2023 — **not** an amendment to BSA statutory text itself.
3. **India Code Record (`handle/123456789/21494`):**
   - Local baseline `a2023-47.pdf` reflects consolidation *"As on the 6th October, 2025"*. Live automated fetch returns an Angular SPA shell (`ff3cc0f5...`).
