# VerdictReason Phase 3C.3.3 — Controlled BSA Human Approval Protocol

> **Governance Rule:** Automated comparison in `bsa_audit.py` NEVER promotes a record. Promotion to `human_verified` is permitted **only** via `bsa_review.transition_review_status()` after qualified human legal review.

---

## 1. Eight-Stage Controlled Approval Workflow

1. **Source Acquisition:** Qualified reviewer obtains current official India Code / eGazette documents and records SHA-256 hashes and notification metadata.
2. **Statutory Text Verification:** Reviewer compares `associated_chunk_ids` against the official text (sections, subsections, provisos, explanations, illustrations, and Schedule Parts A & B) and moves `pending_review` → `in_review` via `transition_review_status()`.
3. **Amendment Currency Verification:** Reviewer confirms whether any post-`2025-10-06` amendment or corrigendum applies and records `amendment_or_corrigendum_reference` where applicable.
4. **Discrepancy Assessment:** Any textual/provenance issue is logged separately as a `DiscrepancyRecord` (`open`, `awaiting_legal_confirmation`, or `requires_source_correction`) and transitioned via `discrepancy_found` / `awaiting_legal_confirmation`. For Section 143 (`BSA-DISC-001`), resolution requires `resolve_discrepancy()` with `resolution_notes`, `resolved_by_role`, and `resolved_date`.
5. **Reviewer Evidence Submission:** Reviewer provides non-empty `reviewer_identity_or_role`, valid ISO `YYYY-MM-DD` `review_date`, and non-empty `verification_evidence`.
6. **Independent Review (Where Required):** Provisions with resolved discrepancies (`Section 143`) or complex procedural/certificate structures (`Section 63`, `SCHEDULE_PART_A`, `SCHEDULE_PART_B`) undergo second-reviewer confirmation before sign-off.
7. **Final Sign-Off:** `transition_review_status(..., target_status="human_verified", reviewer_sign_off=True)` succeeds **only** when `validate_review_record()` confirms zero unresolved discrepancies and all required evidence fields are populated.
8. **Controlled Promotion Authorization:** Only after all `172` entries are `human_verified` and explicit database/architecture authorization is granted may any future phase integrate the corpus with Supabase or production retrieval.

---

## 2. Fail-Closed Governance Guarantees (`backend/src/bsa_review.py`)

- `pending_review -> human_verified` is blocked (`ValueError`).
- `human_verified` without `reviewer_identity_or_role`, `review_date`, `verification_evidence`, `reviewer_sign_off=True`, or with any unresolved `DiscrepancyRecord` raises `ValidationError`.
- Material reset (`human_verified -> discrepancy_found | rejected`) clears `reviewer_sign_off=False` and clears prior `verification_evidence`.
