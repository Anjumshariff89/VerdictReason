# VerdictReason — BSA Human Legal Review Execution Guide

**Document Status:** Handoff Ready for Qualified Human Legal Reviewers  
**Corpus Scope:** *The Bharatiya Sakshya Adhiniyam, 2023* (Act No. 47 of 2023), consolidated baseline `as_on_2025-10-06`  
**Previous Reported Execution Baseline:** `172` statutory/schedule entries (`pending_review`), `184` corpus chunks (`pending_review`), `0` reviewer sign-offs, `163` single-chunk entries, `9` multi-chunk entries spanning `21` chunks, `12` continuation chunks, `BSA-DISC-001` unresolved (`awaiting_legal_confirmation`), statutory currency `currency_unconfirmed`  
**Production Status:** `BSA STATUS: NOT_PRODUCTION_READY`

---

## 1. Purpose & Review Scope

This guide governs the qualified human legal review of all `172` statutory and schedule entries in `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` and all `184` corpus chunks in `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`.

**Distinct Verification Stages (Do Not Conflate):**
- **Technical corpus validation:** Deterministic extraction, chunking, and schema checks (`171` `verified_match`, `1` `text_mismatch` in automated baseline).
- **Source authenticity verification:** Official primary source retrieval and SHA-256 verification.
- **Statutory text comparison:** Word-for-word comparison against authoritative official publications.
- **Legal interpretation:** Qualified legal analysis of provisions, amendments, and discrepancies.
- **Qualified reviewer approval:** Explicit `human_verified` transition with strict Boolean `reviewer_sign_off=True`.
- **Production authorization:** Separate release-gate decision only after all legal, currency, discrepancy, and deployment blockers are closed.

- **Statutory Entries (`172`):** Sections `1`–`170` (`BSA_CL_1` through `BSA_CL_170`), `SCHEDULE_PART_A`, and `SCHEDULE_PART_B`.
- **Corpus Chunks (`184`):** `163` single-chunk entries (`1:1`) plus `21` chunks across `9` multi-chunk entries (`BSA_CL_2`: 2, `BSA_CL_6`: 2, `BSA_CL_19`: 2, `BSA_CL_39`: 2, `BSA_CL_52`: 2, `BSA_CL_63`: 5, `BSA_CL_119`: 2, `BSA_CL_132`: 2, `BSA_CL_141`: 2), including `12` continuation chunks (`is_continuation: true`).

---

## 2. Reviewer Identity, Qualification & Prerequisites

1. **Qualification & Authorization:** Review and sign-off may only be performed by a qualified Indian legal professional (e.g., Advocate / Legal Researcher authorized by project governance) with access to authoritative official Indian statutory publications. Note that the current offline workspace does **not** include a dedicated qualification/credential field or offline RBAC; reviewer authorization must be verified and logged externally before starting a review session.
2. **Authoritative Reference Access:** Reviewers must independently verify statutory text against official India Code / Gazette of India publications (see [BSA_AUTHORITATIVE_SOURCE_VERIFICATION_CHECKLIST.md](BSA_AUTHORITATIVE_SOURCE_VERIFICATION_CHECKLIST.md)).
3. **Offline Workspace Tooling:** Use `backend/src/bsa_workspace.py` (`get_entry_view()`, `get_section_143_screen()`, `record_entry_decision()`, `adjudicate_section_143_discrepancy()`) in an authorized offline session. Do not edit raw JSON/JSONL files by hand.
4. **No Placeholder Values:** Placeholder identities (e.g., `"reviewer"`, `"TBD"`, `"N/A"`) and placeholder evidence (`< 5` non-whitespace characters) are rejected by `HumanReviewRecord` in `backend/src/bsa_review.py`.

---

## 3. Entry-by-Entry Review Procedure (`172` Entries)

For every statutory or schedule entry (`BSA_CL_1`–`BSA_CL_170`, `SCHEDULE_PART_A`, `SCHEDULE_PART_B`):

1. **Identify Statutory Entry & Associated Chunks:** Inspect the entry via `get_entry_view()`, confirming Act (`The Bharatiya Sakshya Adhiniyam, 2023`, Act No. 47 of 2023), section/schedule number, subsection/clause numbering, heading/marginal note, and all linked `chunk_ids`.
2. **Check Continuation Chunks:** Identify whether any linked chunk has `is_continuation: true` and review all chunks of a multi-chunk section together.
3. **Obtain Authoritative Publication:** Consult the official India Code / Gazette of India text for the provision.
4. **Compare Exact Statutory Wording:** Compare the stored text against the authoritative source, word-for-word and punctuation-for-punctuation, including provisos, explanations, illustrations, and Schedule Parts A & B.
5. **Check Completeness, Segmentation & Extraction Errors:** Confirm no subsections, provisos, explanations, or illustrations are truncated, duplicated, or merged with adjacent sections, and check for line-wrap hyphenation or formatting issues.
6. **Check Commencement & Amendments:** Confirm commencement (`S.O. 849(E)`, effective `2024-07-01`) and check whether any post-`2025-10-06` amendment Act, corrigendum, or notification affects the provision.
7. **Check Unresolved Discrepancies:** Confirm whether any discrepancy applies (`BSA-DISC-001` or newly discovered issues). An entry with any unresolved discrepancy **cannot** be promoted to `human_verified`.
8. **Record Evidence, Findings & Decision:** Record `in_review`, `discrepancy_found`, `rejected`, or `human_verified` (only when all checks pass and evidence is complete). Keep unresolved items blocked.

---

## 4. Chunk & Continuation-Chunk Review Procedure (`184` Chunks)

For every chunk associated with an entry (including the `12` continuation chunks across the `9` multi-chunk entries):

1. **Verify Source & Reference:** Confirm `document_id`, `source_hash` (`554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`), `section_number`, `parent_section_id`, `page_start`, and `page_end`.
2. **Verify Text Accuracy:** Confirm `chunk_text` matches the authoritative statutory wording without extraneous headers, footers, or watermarks.
3. **Review Continuation Chunks in Full Statutory Context:** Never approve a continuation chunk in isolation if its meaning depends on preceding or following text. Verify clean split boundaries across all parts (`part_0`, `part_1`, etc.) and confirm no text is lost or duplicated between consecutive chunks.
4. **Verify Entry Association:** Confirm `chunk_id` maps to the exact corresponding `entry_id` in `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`.
5. **Verify Status & Evidence:** Confirm `verification_status` remains `pending_review` until the parent entry and all associated chunks pass review with recorded audit evidence.

---

## 5. Required Authoritative Evidence

Reviewers must record concrete, non-placeholder evidence for every decision:

- **`reviewer_identity_or_role`:** Full name/role or authorized reviewer identifier (must not be blank or placeholder).
- **`review_date`:** Valid ISO-8601 calendar date (`YYYY-MM-DD`), non-future.
- **`verification_evidence` (`evidence_reference`):** Specific citation of the authoritative source consulted (e.g., official Gazette/India Code title, Act/Notification number, consolidation date, page/section verified, and retrieval/verification reference; minimum 5 non-whitespace characters).
- **`verification_notes`:** Concise summary of comparison outcome or any discrepancy observed.

---

## 6. Explicit Reviewer Sign-Off & Outcomes

Recommended workflow outcomes (preserving existing records unchanged until reviewed):
- `PENDING_REVIEW` (`pending_review`) — Initial unverified state.
- `REVIEW_IN_PROGRESS` (`in_review`) — Active review started; not yet approved.
- `REJECTED` (`rejected`) / `DISCREPANCY_FOUND` (`discrepancy_found`) — Blocked due to textual error, missing context, or unresolved discrepancy.
- `HUMAN_VERIFIED` (`human_verified`) — Legitimate approval assigned **only** when:
  1. Workflow state passes through `in_review` (direct `pending_review -> human_verified` is prohibited by `bsa_review.py`).
  2. `reviewer_sign_off` is explicitly set to strict Boolean `True` (missing, `False`, `None`, string `"true"`, and integer `1` fail closed in `is_passage_verified()` and `lookup_verified_bsa_section()`).
  3. All `discrepancy_records` linked to the entry have `status == "resolved"` and `resolved is True`.
  4. `currency_status` is confirmed against current official sources.

---

## 7. Audit-Trail Requirements

- Every decision recorded via `bsa_workspace.py` appends an event to `audit_trail` with sequential `seq`, `prev_hash`, and SHA-256 `event_hash`, verified by `verify_audit_trail()`.
- Writes use atomic file replacement with cross-process locking (`save_workspace_session()`).
- Currently, `audit_trail` in `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json` contains `0` events; reviewers must preserve session workspace files separately from protected baseline artifacts until formal release sign-off.

---

## 8. Discrepancy Handling & `BSA-DISC-001` (Section 143(2))

For any newly discovered or existing discrepancy:
1. Record or inspect the discrepancy in the discrepancy register without marking it resolved prematurely.
2. Keep affected entries blocked (`discrepancy_found` / `awaiting_legal_confirmation`) until resolved with authoritative evidence.

**Dedicated Instructions for `BSA-DISC-001 — Section 143(2)`:**
- **Location:** Section `143(2)`, Page `46`, Chunk `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0`.
- **Issue:** Raw PDF line-wrap `"examination -in-\nchief"` was normalized to `"examination-in-chief"` during offline extraction (`automated_comparison_status: text_mismatch`).
- **Status:** Remains `awaiting_legal_confirmation` (`resolved: false`). Do not resolve without authoritative evidence.
- **Required Legal Determination:** Compare Section `143(2)` against the official Gazette print of Act No. 47 of 2023 and India Code consolidated text to determine whether `"examination-in-chief"` is the legally accurate wording or whether exact raw PDF spacing must be preserved/escalated.
- **Resolution Steps:**
  1. Inspect via `get_section_143_screen(workspace)`.
  2. Adjudicate via `adjudicate_section_143_discrepancy()` with `resolution_notes`, `resolved_by_role`, and `resolved_date` (or reject/request source correction).
  3. Only after `BSA-DISC-001` has `status == "resolved"` and `resolved is True` may `BSA_CL_143` be evaluated for `human_verified`.

---

## 9. Explicit Production-Blocking Conditions

Production deployment or live statutory ingestion (`statutory_corpus_chunks`) remains **BLOCKED** while **any** of the following hold:
1. Any of the `172` entries or `184` chunks is not `human_verified` with `reviewer_sign_off is True`.
2. `BSA-DISC-001` or any newly logged discrepancy remains unresolved.
3. Post-`2025-10-06` statutory currency remains `currency_unconfirmed`.
4. `backend/src/statutory_resolver/data/mappings.v1.json` remains unpopulated/unverified (`0` entries).
5. `statutory_corpus_chunks` SQL migration (`backend/sql/bsa_corpus_proposed.sql`) has not been authorized and applied.
