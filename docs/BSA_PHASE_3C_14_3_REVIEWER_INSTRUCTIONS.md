# VerdictReason Phase 3C.14.3 — Reviewer Instructions

1. **Interactive Browser Acquisition Only:** Open `https://www.indiacode.nic.in/handle/123456789/21494` and `https://egazette.gov.in/` in a standard browser without bypassing TLS certificate checks or portal security controls.
2. **Stage Separately:** Save downloaded official PDFs under `backend/data/raw/bsa/incoming/` (never overwrite `backend/data/raw/bsa/a2023-47.pdf`, `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`, or `mappings.v1.json`).
3. **Compute & Record SHA-256:** Compute SHA-256 of each downloaded file and record all fields in `BSA_PHASE_3C_14_3_SOURCE_EVIDENCE_WORKSHEET.md`.
4. **Distinguish Cross-References from Amendments:** Confirm whether any 2025/2026 Gazette notification (such as `G.S.R. 1017(E)`) merely references BSA in another enactment's rules versus amending BSA text itself.
5. **Adjudicate Only with Hardened Models:** Keep `currency_unconfirmed` until all required official documents are authenticated; submit section-level approvals and `BSA-DISC-001` resolution exclusively via `backend/src/bsa_review.py` (`transition_review_status()`, `resolve_discrepancy()`).
