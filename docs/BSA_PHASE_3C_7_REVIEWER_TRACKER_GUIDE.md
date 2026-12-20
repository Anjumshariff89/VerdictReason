# Phase 3C.7 — Reviewer Tracker & Section 143 Issue Guide

## 1. Structured 172-Entry / 184-Chunk Tracker
- **Authoritative Tracker File:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` (reused directly without creating a duplicate tracker).
- **Tracked Fields Per Entry (`172` entries, `184` chunks):** `entry_id`, `section_or_schedule`, `chunk_ids`, `reviewer_identity_or_role` (`null` / unassigned), `persisted_enum_status` (`pending_review`), `review_date` (`null`), `baseline_source_reference` (`as_on_2025-10-06`), `evidence_reference` (`null`), `display_label` (`"Not yet reviewed"`), `sign_off` (`false`), and `legal_questions`.
- **Governance Rule:** All `172` entries remain unassigned and `pending_review` until genuine reviewer payloads are supplied and validated through `bsa_review.transition_review_status()`.

## 2. Dedicated Issue Record — `BSA-DISC-001` (Section 143(2))
- **Issue ID / Section / Page:** `BSA-DISC-001` | Section `143(2)` | PDF Page `46` | Chunk `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`
- **Baseline PDF SHA-256:** `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
- **Original PDF Extraction (`a2023-47.operative.txt`):** `"...testified on his examination -in-\nchief."`
- **Processed Corpus Text:** `"...testified on his examination-in-chief."`
- **Classification:** `incorrect_punctuation` / `formatting_difference` (PDF line-wrap normalization)
- **Reviewer Question:** Does `"examination-in-chief"` match the official Gazette wording of Section `143(2)`?
- **Required Evidence:** Official Gazette/India Code confirmation + `resolution_notes`, `resolved_by_role`, and ISO `resolved_date` via `bsa_review.resolve_discrepancy()`.
- **Resolution Status:** **Unresolved** (`awaiting_legal_confirmation`, `resolved: false`).
