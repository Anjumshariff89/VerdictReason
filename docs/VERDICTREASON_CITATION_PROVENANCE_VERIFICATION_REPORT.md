# VerdictReason — Citation & Provenance Verification Report

**Date:** `2026-12-21`
**Status:** `JUDICIAL_RESEARCH_TECHNICALLY_VERIFIED`

- **`RetrievedCase` Schema (`backend/src/schemas.py`):** Now preserves `chunk_id`, `document_type`, `source_url`, `source_authority`, `page_start`, `page_end`, `source_hash`, `source_doc_hash`, and `verification_status`.
- **Auditor Gate (`backend/src/auditor_gate/`):** Verified `finalize_response()` strips fabricated `case_id`s (e.g. `FABRICATED_999`), preserves retrieved citations, attaches transition notices + disclaimers, and sanitizes `AgentTrace` (`sanitize_trace()`).
