# VerdictReason — Human Legal Review Package (BSA, 2023)

**Package Status:** `READY_FOR_QUALIFIED_HUMAN_REVIEW`
**Production Status:** `NOT_PRODUCTION_READY`
**Baseline Corpus:** `172` statutory/schedule entries (`Sections 1–170` + `Schedule Part A` & `Part B`), `184` mapped chunks (`0/172` signed off)

---

## 1. Scope & Non-Negotiable Governance Rules
1. Do **not** infer legal approval from automated text extraction or hash checks.
2. Every entry (`172`) and mapped chunk (`184`) starts in `pending_review` with `reviewer_sign_off=False`.
3. Only a qualified Indian legal reviewer may transition an entry to `human_verified` via `backend/src/bsa_workspace.py` / `backend/src/bsa_review.py` with explicit `reviewer_sign_off=True`, valid reviewer identity/qualification, non-placeholder verification evidence, and a valid past/present ISO date.
4. `backend/data/raw/bsa/a2023-47.pdf` (`554B2B4AE3D9F09BF31E6E1BA2B2CB8A4E7F4F5FFD6F3156736752CBBCE116D5`) and `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl` (`81400BA0EB929700B8D85A0397ECB3F39926C5A53B9DCBBC384291A9744CD0A9`) are protected baseline artifacts.

## 2. Corpus Coverage (`172` Entries / `184` Chunks)
- **Workspace File:** `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`
- **Offline CLI Tool:** `backend/src/bsa_workspace.py` (strictly offline local use; atomic writes + SHA-256 audit hash chain)
- **Entries:** `BSA_CL_1` through `BSA_CL_170` (Sections `1–170`) plus `2` Schedule entries (`Part A`, `Part B`), mapped to `184` chunks in `bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`.

## 3. Source Provenance & Incoming PDF Authentication Requirements
- **Baseline Source:** India Code BSA 2023 (`as_on_2025-10-06`, 54 pages, SHA-256 `554B2B4A...116D5`), commencement via MHA Notification S.O. 849(E) dated `2024-02-23` (effective `2024-07-01`).
- **Required Before Final Currency Sign-Off:**
  1. Acquire the latest consolidated India Code BSA PDF (post-`2025-10-06`) via a networked browser and check eGazette (`egazette.gov.in`) for any amendments, corrigenda, or notifications after `2025-10-06`.
  2. Record official URL, issuing authority, Gazette/notification number, publication/effective dates, retrieval date, and SHA-256 hash for every incoming file in `backend/data/raw/bsa/icoming/`.

## 4. Discrepancy `BSA-DISC-001` — Section 143(2)
- **Register:** `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`
- **Target Chunk:** `bsa_2023_act47__as_on_2025-10-06__sec_143__part_0` (Baseline PDF page `46`)
- **Issue:** Raw PDF line-wrap `'examination -in-\nchief'` was normalized to `'examination-in-chief'` during Phase 3C.2A.6 offline extraction.
- **Current Status:** `awaiting_legal_confirmation` (`resolved: false`)
- **Required Action:** Qualified reviewer must compare against the authoritative India Code / Gazette PDF and adjudicate via `adjudicate_section_143_discrepancy()` with explicit resolution notes, role, and date.

## 5. Reviewer Qualification, Sign-Off & Disagreement Procedure
- **Reviewer Qualification:** Qualified Indian legal professional (Advocate / Bar Council enrolment, LL.M./legal researcher, or authorized statutory reviewer) with verifiable `reviewer_id`, `reviewer_name`, and `reviewer_qualification`.
- **Status Transitions (`bsa_review.py`):** `pending_review` -> `in_review` -> `human_verified` | `rejected` | `discrepancy_found` | `awaiting_legal_confirmation`.
- **Disagreement / Escalation:** Any textual ambiguity, missing proviso/illustration, or post-`2025-10-06` amendment must be logged as a `DiscrepancyRecord` (`discrepancy_found` / `awaiting_legal_confirmation`) and blocks `human_verified` until resolved.

## 6. Final Legal Approval Checklist (All Required Before `human_verified` / Production)
- [ ] Post-`2025-10-06` India Code & eGazette currency verified with authenticated PDFs & SHA-256 manifests.
- [ ] `172/172` statutory/schedule entries and `184/184` chunks reviewed and signed off (`reviewer_sign_off=True`).
- [ ] `BSA-DISC-001` formally adjudicated (`resolved=True`).
- [ ] Cross-statute mappings in `backend/src/statutory_resolver/data/mappings.v1.json` legally approved (if enabled).
- [ ] Audit hash chain verified (`verify_audit_trail`) prior to authorized database ingestion.
