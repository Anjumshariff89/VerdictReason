# VerdictReason Phase 3D.1 — Practical Human Legal Review Execution Guide

> **Audience:** Qualified Indian Legal Reviewers | **Governance Engine:** `backend/src/bsa_review.py` | **Template:** `docs/BSA_REVIEW_PACKET_TEMPLATE.json` (v2.0)

## 1. How to Review a Provision (`172` Entries / `184` Chunks)
1. **Locate Entry & Chunks:** Look up `entry_id` and `chunk_ids` in `BSA_PHASE_3C_16_REVIEW_TRACKING_REGISTER.md` (or `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`), and open `backend/data/raw/bsa/a2023-47.pdf` at `source_page_references`.
2. **Start Review (`pending_review` → `in_review`):** Supply non-placeholder `reviewer_identity_or_role` and non-future `review_date` (`YYYY-MM-DD`) via `transition_review_status()`.
3. **Compare Text & Check Currency:** Verify all mapped chunks (`184` total) against the official India Code / Gazette print (subsections, provisos, explanations, illustrations, Schedule forms) and confirm post-`2025-10-06` currency.

## 2. Recording Decisions (`bsa_review.py`)
- **Approve (`human_verified`):** Only when zero unresolved discrepancies remain, and you supply non-placeholder `reviewer_identity_or_role`, non-future `review_date`, `verification_evidence` (`>= 5` chars citing official source & page), and `reviewer_sign_off=True` (strict bool).
- **Request Correction / Clarification (`discrepancy_found` / `awaiting_legal_confirmation`):** Log a `DiscrepancyRecord` separately (`category`, `description`, `reported_by_role`, `reported_date`) without editing chunk text directly. Resolve only via `resolve_discrepancy()` with `resolution_notes` (`>= 5` chars), `resolved_by_role`, and `resolved_date`.
- **Reject (`rejected`):** Transition to `rejected` with notes explaining the defect; reopening later requires `reopen_reason` and `reviewer_identity_or_role`.
