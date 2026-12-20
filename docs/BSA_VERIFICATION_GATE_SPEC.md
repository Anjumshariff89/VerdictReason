# VerdictReason — BSA Verification-Gate Specification

> **Status:** All `172` entries and `184` chunks remain `pending_review` (`sign_off: false`). Post-`2025-10-06` live upstream sources are **`UNVERIFIED/MISSING`**. Production ingestion and `/api/analyze` integration remain **BLOCKED**.

---

## 1. Verified Baseline Integrity & Provenance
- **Baseline PDF:** `backend/data/raw/bsa/a2023-47.pdf`
- **SHA-256:** `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
- **Metadata (`backend/data/raw/bsa/a2023-47.meta.json`):**
  - `source_url`: `https://www.indiacode.nic.in/bitstream/123456789/20063/1/aa202347.pdf`
  - `publication_date`: `2023-12-25` | `commencement_date` / `effective_date`: `2024-07-01`
  - `retrieval_date`: `2026-12-19` | `source_version`: `as_on_2025-10-06` | `extraction_method`: `native_pdf`
- **Counts & Schedule Coverage:** `172` checklist entries (`170` sections `1`–`170` + `SCHEDULE_PART_A` + `SCHEDULE_PART_B`), `184` chunks (`0` orphans, `0` duplicates).
- **Upstream Staged Path (`backend/data/raw/bsa/incoming/`):** **`UNVERIFIED/MISSING`** (`0` staged files; diffing is gated on staged source presence).

---

## 2. `BSA-DISC-001` (Section 143(2)) Adjudication Packet
- **Record (`BSA_DISCREPANCY_REGISTER.json`):** `BSA-DISC-001` | Section `143(2)` | Page `46` | Chunk `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0` | Status `awaiting_legal_confirmation` (`resolved: false`).
- **Discrepancy:** Raw PDF Page `46` / `a2023-47.operative.txt` contains `"...testified on his examination -in-\nchief."`, normalized in `sec_143__part_0` to `"...testified on his examination-in-chief."`.
- **Required Statutory Text Comparison:** Compare against official Gazette / India Code print of Section `143(2)` (verifying `"examination-in-chief"` and surrounding terms `"examined -in-chief"`, `"cross-examination"`, `"re-examined"`).
- **Disposition Guidance (mapped onto `bsa_review.py`):**
  1. `confirm_normalization_and_resolve` — Confirm `"examination-in-chief"` matches official Gazette text and resolve via `bsa_review.resolve_discrepancy()`.
  2. `revert_to_raw_pdf_spacing` — Reject normalization, set `status="requires_source_correction"` (`resolved=false`), and regenerate offline chunk if Gazette requires exact spacing.
  3. `escalate_for_gazette_corrigendum` — Retain `status="awaiting_legal_confirmation"` (`resolved=false`) pending official corrigendum check.
- **Synchronized Governance Fields (`BSA_REVIEW_PACKET_TEMPLATE.json` v2.0 & `bsa_review.py`):**
  - **Discrepancy Resolution (`DiscrepancyRecord` / `resolve_discrepancy()`):** `resolved_by_role` (resolver identity/role), `resolved_date` (ISO `YYYY-MM-DD`, non-future), `resolution_notes` (`>= 5` non-whitespace chars, non-placeholder), `status="resolved"`, and `resolved=True` (strict boolean).
  - **Entry Review & Legal Authorization (`HumanReviewRecord` / `transition_review_status()`):** `reviewer_identity_or_role` (reviewer identity), `review_date` (ISO `YYYY-MM-DD`, non-future), `verification_evidence` (`>= 5` non-whitespace chars, non-placeholder), `review_status="human_verified"`, and `reviewer_sign_off=True` (strict boolean) — permitted only after `BSA-DISC-001` is `resolved`. Technical schema validation does not establish legal correctness.

---

## 3. Batched Human-Review & Release-Gate Specification
### A. Batching Rules
1. **Standard Statutory Batches:** Group Sections `1`–`170` into chapter-aligned batches (prioritizing high-risk evidentiary provisions such as Section `63` electronic records and Section `143` first).
2. **Schedule & Amendment Batch (Separate Gate):** Review `SCHEDULE_PART_A`, `SCHEDULE_PART_B` (Page `52–53`), and any post-`2025-10-06` amendments/corrigenda in a dedicated batch requiring second-reviewer confirmation.

### B. Conflict / Diff Gating on Staged Sources
- Diffing MUST run **only** when `backend/data/raw/bsa/incoming/` contains `>= 1` staged official file with a valid SHA-256 and metadata manifest (never run unconditional diffs against missing upstream paths).
- Any staged-source difference must be logged in a discrepancy register without auto-overwriting `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`.

### C. Mandatory Exit Criteria Before Enabling Any Future `bsa_verified` Supabase Ingestion Flag
1. **Upstream Currency Confirmed:** Live post-`2025-10-06` India Code / eGazette source acquired (`SHA-256` recorded) and diffed (`0` unresolved substantive diffs).
2. **100% Entry & Chunk Sign-Off:** `172 / 172` entries (`184 / 184` chunks) transitioned to `human_verified` with `reviewer_sign_off=True` via `bsa_review.transition_review_status()`.
3. **Discrepancy Closure:** `BSA-DISC-001` and any newly logged discrepancies have `status == "resolved"` and `resolved == True`.
4. **Schema & Retrieval Authorization:** Explicit operator approval of `backend/sql/bsa_corpus_proposed.sql` and `backend/src/retriever.py` / `mappings.v1.json` integration.
