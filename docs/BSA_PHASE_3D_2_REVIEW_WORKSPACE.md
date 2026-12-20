# VerdictReason Phase 3D.2 — Human Legal Review Workspace

- **Module:** `backend/src/bsa_workspace.py` (strictly offline; not imported by `app.py` or `retriever.py`)
- **Default Read-Only Input:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` + `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`

## Capabilities
1. **Single-Entry View (`get_entry_view` / `--view <id_or_section>`):** Displays statutory entry metadata, source references, page numbers, SHA-256 hash, legal questions, discrepancy references, and full mapped chunk texts.
2. **Progress Dashboard (`get_progress_dashboard` / `--dashboard`):** Tracks `total_entries`, `pending_entries`, `in_review_entries`, `approved_entries`, `rejected_entries`, `discrepancy_entries`, `unresolved_discrepancies`, `unresolved_source_currency_entries`, `audit_trail_events`, and `production_status`.
3. **Section 143(2) Discrepancy Screen (`get_section_143_screen` / `--sec143`):** Displays `BSA-DISC-001` raw PDF Page `46` wording, operative text, processed chunk wording, SHA-256, and resolution fields.
4. **Validated Decision & Audit Trail (`record_entry_decision`, `adjudicate_section_143_discrepancy`):** Wraps `bsa_review.py` fail-closed validators and appends immutable audit-trail events.
