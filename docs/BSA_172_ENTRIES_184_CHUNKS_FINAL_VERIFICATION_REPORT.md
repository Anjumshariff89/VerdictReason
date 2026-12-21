# BSA 172 Entries & 184 Chunks — Final Verification Report

**Execution Date:** `2026-12-21`
**Machine-Generated Mapping:** `backend/data/processed/bsa_phase4/entry_chunk_evidence_audit.json` & `backend/data/processed/bsa_phase4/preliminary_review_batches.json`

---

## 1. Automated Inventory & Matching Counts
- **Total Entries:** `172` (`163` one-to-one, `9` one-to-many = `184` chunks; `0` many-to-one; `0` unmatched chunk references)
- **Total Chunks:** `184` (`184/184` page anchors, `184/184` 64-hex SHA-256 hashes)
- **Technically Matched (vs. `2025-10-06` PDF):** `171` entries / `183` chunks
- **Technically Unmatched / Discrepancy (`BSA-DISC-001`):** `1` entry (`BSA_CL_143`) / `1` chunk (`bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`)
- **Ambiguous Relationships:** `0`
- **Human Reviewed:** `0`
- **Human Approved:** `0`
- **Human Rejected:** `0`
- **Pending:** `171` (preliminary baseline eligible; blocked on post-`2025-10-06` currency for final sign-off)
- **Blocked:** `1` (`BSA_CL_143` blocked on `BSA-DISC-001`)

## 2. Human Review Matrix Schema (`bsa_workspace.py` / `bsa_review.py`)
Every entry in `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` and `preliminary_review_batches.json` tracks: `entry_id`, `chunk_ids`, `baseline_source_reference`, `source_page_references`, `reviewer_decision`, `reviewer_identity_or_role`, `reviewer_qualification` (via workflow), `review_date`, `verification_notes`, `verification_evidence`, conflict-of-interest checklist, and strict Boolean `reviewer_sign_off` (`false` on all `172/172` entries).
