# VerdictReason Phase 3C.8A — Source Comparison Protocol (Prep Only)

> **Constraint:** Keep raw extracted text strictly separate from normalized text, preserve `BSA-DISC-001` (Section `143(2)`) evidence for human review, and **never** silently normalize away legally meaningful wording or auto-overwrite the offline corpus.

---

## 1. Reproducible Comparison Procedure (For Newly Acquired Official PDF)
1. **Hash & Provenance Gate:** Compute SHA-256 of the newly acquired official PDF and verify it differs from or matches `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5` (`a2023-47.pdf`).
2. **Raw Extraction Isolation:** Extract page-by-page native text from the new PDF into a separate temporary/new artifact (`*.raw_pages.jsonl` / `*.raw_operative.txt`) without modifying `a2023-47.operative.txt` or `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`.
3. **172-Entry / 184-Chunk Diff:** Compare all `170` statutory sections (`1`–`170`) and both Schedule parts (`SCHEDULE_PART_A`, `SCHEDULE_PART_B`) across:
   - Section numbers and headings
   - Substantive wording, subsections, and clauses
   - Provisos, explanations, and illustrations
   - Schedule certificate forms
   - Post-`2025-10-06` amendments, insertions, omissions, or corrigenda
4. **Classification & Discrepancy Logging:**
   - Classify each difference separately as `substantive_amendment`, `corrigendum`, `formatting_difference`, or `extraction_artifact`.
   - Preserve `BSA-DISC-001` (Section `143(2)`, Page `46`: `examination -in-\nchief` vs `examination-in-chief`) as `awaiting_legal_confirmation` until qualified human confirmation via `bsa_review.resolve_discrepancy()`.
   - Record all findings in a separate comparison report without auto-promoting any `pending_review` entry.
