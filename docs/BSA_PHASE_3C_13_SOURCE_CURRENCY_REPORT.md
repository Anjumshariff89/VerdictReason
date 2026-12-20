# VerdictReason Phase 3C.13 — Source Currency & Comparison Workflow Report

## 1. Statutory Currency Assessment
- **Verified Baseline Date:** `2025-10-06` (`backend/data/raw/bsa/a2023-47.pdf`).
- **Post-`2025-10-06` Currency Status:** **`currency_unconfirmed`** — Automated access to live India Code (`SPA shell`) and `egazette.gov.in` (`TLS verification failure`) could not retrieve post-`2025-10-06` documents. Whether updates to the `2025-10-06` corpus are required **cannot be established** until an external reviewer manually downloads and inspects live India Code / eGazette records.

## 2. 172-Entry / 184-Chunk Source Comparison Workflow
When any new official PDF/Gazette document is staged separately under `backend/data/raw/bsa/incoming/` with SHA-256 and provenance metadata:
1. **Text & Provision Diff:** Compare all `170` sections (`1`–`170`) and `2` Schedule parts (`SCHEDULE_PART_A`, `SCHEDULE_PART_B`) across `184` chunks for added, omitted, or modified wording and changed section/cross-references.
2. **OCR & Extraction Checks:** Baseline uses `native_pdf` (`0` OCR chunks); flag any OCR inconsistencies if scanned Gazette supplements are introduced.
3. **Whitespace & Hyphenation Separation:** Keep line-wrap/whitespace differences separate from substantive wording changes (never auto-overwrite `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`).
4. **Page Provenance & Currency:** Baseline has `0` missing page references (`184/184` populated); retain `currency_unconfirmed` until live post-`2025-10-06` comparison is completed.
