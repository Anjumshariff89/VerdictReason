# VerdictReason Phase 3C.13 — Human Legal Review Guide

- **Validated Models (`backend/src/bsa_review.py`):** All review records MUST pass `HumanReviewRecord` and `DiscrepancyRecord` (`frozen=True`, `extra="forbid"`, `StrictBool`, `>= 5`-char evidence/resolution notes, non-placeholder, non-future `YYYY-MM-DD` dates).
- **Workspace & Template:**
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` (`172` entries, `184` chunks)
  - `docs/BSA_REVIEW_PACKET_TEMPLATE.json` (v2.0, directly compatible with `HumanReviewRecord` and `DiscrepancyRecord`)

## Reviewer Requirements
1. **Reviewer Identity & Authorization:** Supply an authentic `reviewer_identity_or_role` (external qualified Indian legal professional; no placeholders).
2. **Statutory Source Verification & Evidence References:** Acquire live India Code / eGazette sources, record SHA-256 hashes, and provide concrete `verification_evidence` (`>= 5` chars, referencing official source & page).
3. **Review Dates & Statuses:** Record valid non-future `YYYY-MM-DD` `review_date`; transition `pending_review -> in_review -> human_verified` only via `transition_review_status()`.
4. **Discrepancy Adjudication & Independent Review:** Resolve `BSA-DISC-001` (and any new discrepancies) via `resolve_discrepancy()` with second-reviewer confirmation for Section `143`, Section `63`, and Schedule Parts A & B.
5. **Audit Trail Expectations:** Never mutate original `chunks.jsonl` or `a2023-47.pdf`; preserve immutable records and full JSON round-trips.
