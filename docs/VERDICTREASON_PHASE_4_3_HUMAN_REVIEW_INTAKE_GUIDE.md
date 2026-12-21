# VerdictReason — Phase 4.3 Human Legal Review & Annotation Intake Guide

**BSA Corpus Scope:** `172` entries / `184` chunks (`0` reviewed, `4` batches in `docs/VERDICTREASON_PHASE_4_1_LEGAL_REVIEW_BATCH_PLAN.md`)
**Evaluation Scope:** `10` queries in `backend/eval/eval_queries.v2.jsonl` (`10/10` `PENDING_HUMAN_ANNOTATION`)

---

## 1. Qualified Legal Reviewer Intake Checklist (BSA Corpus)
Every reviewer submission via `backend/src/bsa_workspace.py` must record:
- [ ] **Reviewer Identity & Qualifications:** Full legal name, Bar Council / academic qualification, and relevant Indian criminal/evidence law expertise.
- [ ] **Conflict-of-Interest Declaration:** Explicit confirmation of independence (no conflict of interest).
- [ ] **Assigned Batch / Entries & Chunks:** Exact `entry_id`s and `chunk_id`s reviewed.
- [ ] **Source Documents Reviewed:** Authenticated `source_document_id`, SHA-256, and PDF page anchor(s).
- [ ] **Decision & Rationale:** Explicit `human_verified` / `rejected` / `discrepancy_found` / `awaiting_legal_confirmation` decision and written reasoning.
- [ ] **Review Date & Verifiable Sign-Off:** Valid ISO `YYYY-MM-DD` date (not future) and explicit Boolean `reviewer_sign_off=True` (for `human_verified`).

## 2. Evaluation Annotation Intake (`backend/eval/eval_queries.v2.jsonl`)
Qualified annotators must use `backend/eval/annotation_workflow.py` (`load_annotation_dataset`, `apply_annotation_update`, `verify_annotation_audit_trail`, `save_annotation_dataset_atomic`) to populate:
- `expected_case_ids` & `expected_citations` (verified from indexed `bail_judgment_chunks`; `[]` if `expected_abstention=true` or `pure_statutory` without verified statutory corpus)
- `expected_abstention` (`true` | `false`), `query_intent`, `statutory_verification_required`
- `reviewer_id`, `reviewer_name`, `reviewer_qualification`, `evidence_references`, `source_references`, `review_date`, `disagreement_status`, `adjudication_status`, and `annotation_status` (`APPROVED` only when complete).
