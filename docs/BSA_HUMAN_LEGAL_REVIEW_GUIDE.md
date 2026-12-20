# VerdictReason BSA Qualified Human Legal Review Guide (Phase 3C.3)

> **Important:** Automated comparison does **NOT** grant `human_verified` status. Every provision must be reviewed and explicitly signed off by a qualified Indian legal professional using `backend/src/bsa_review.py`.

---

## 1. Review Artifacts

- **Per-entry status & provenance:** `backend/data/processed/bsa_offline/BSA_HUMAN_REVIEW_STATUS.json` (`172` entries, all `pending_review`)
- **Discrepancy register:** `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json` (`1` entry: `BSA-DISC-001` for Section 143)
- **Printable provision checklist:** `backend/data/processed/bsa_offline/a2023-47.human_review_checklist.md`
- **Source PDF:** `backend/data/raw/bsa/a2023-47.pdf` (SHA-256 `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`)

---

## 2. Step-by-Step Reviewer Procedure (Per Provision)

1. **Confirm Source Currency:** Check `https://www.indiacode.nic.in/handle/123456789/21494` and `https://egazette.gov.in/` for any amendment Act or corrigendum affecting the section after `2025-10-06`.
2. **Inspect Offline Text:** Locate the provision's `related_chunk_ids` in `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl` and its `source_page_references` in `a2023-47.pdf`.
3. **Check Automated Outcome & Outstanding Questions:**
   - For **`171` `verified_match` entries:** Confirm subsections, provisos, explanations, illustrations, and punctuation against the official text.
   - For **Section 143 (`BSA-DISC-001`):** Confirm whether `examination-in-chief` matches the official Gazette wording of Section 143(2); resolve `BSA-DISC-001` via `resolve_discrepancy()` with `resolution_notes`, `resolved_by_role`, and `resolved_date`.
   - For **Section 63 & Schedule Part A / Part B:** Verify certificate structure and electronic-record cross-references.
4. **Transition Status:**
   - Move `pending_review` → `in_review` via `transition_review_status()`.
   - Log any new discrepancy via `DiscrepancyRecord` (`open` / `awaiting_legal_confirmation` / `requires_source_correction`) without editing statutory chunk text directly.
   - Promote to `human_verified` **only** when all discrepancies are `resolved` and you supply `reviewer_identity_or_role`, `review_date` (`YYYY-MM-DD`), `verification_evidence`, and `reviewer_sign_off=True`.
