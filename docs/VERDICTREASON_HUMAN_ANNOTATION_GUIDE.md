# VerdictReason — Human Annotation Guide (`eval_queries.v2.jsonl`)

**Dataset:** `backend/eval/eval_queries.v2.jsonl` (`10` queries, currently `10/10` `PENDING_HUMAN_ANNOTATION`)
**Workflow Module:** `backend/eval/annotation_workflow.py`

---

## 1. Purpose
This guide defines the controlled offline process for qualified Indian legal reviewers to annotate `backend/eval/eval_queries.v2.jsonl` with ground-truth case IDs, citations, abstention expectations, and verifiable evidence references.

## 2. Non-Negotiable Rules
1. **Never alter `query_id` or `query` wording.** Every query must remain verbatim.
2. **Never invent case IDs, citations, or statutory conclusions.** Only record `expected_case_ids` and `expected_citations` verified against indexed `bail_judgment_chunks` or verified statutory records.
3. **Leave unreviewed entries as `PENDING_HUMAN_ANNOTATION`.**
4. **Do not approve incomplete records.** `AnnotationRecord` (`backend/eval/annotation_workflow.py`) rejects `annotation_status="APPROVED"` if any required field is missing or placeholder (`"todo"`, `"test"`, `"n/a"`, etc.).

## 3. Required Fields per Annotation
- `query_id` / `query` / `query_intent` (`pure_judicial` | `pure_statutory` | `mixed`) — preserved from dataset.
- `expected_case_ids`: list of verified `case_id` values expected in retrieval (empty `[]` if `expected_abstention=True` or `pure_statutory` with no verified statutory corpus).
- `expected_citations`: list of verified citation strings expected in the grounded answer.
- `expected_abstention`: `true` if the system must abstain; `false` if grounded synthesis is expected.
- `statutory_verification_required`: `true` when statutory text verification is required.
- `reviewer_decision`: `"pending"` | `"approved"` | `"rejected"` | `"needs_adjudication"`.
- `reviewer_id`, `reviewer_name`, `reviewer_qualification`: non-empty, non-placeholder reviewer credentials (e.g., Bar Council registration / LL.M. / Advocate).
- `evidence_references` & `source_references`: at least one verifiable reference (e.g., `bail_judgment_chunks:<case_id>`, judgment PDF page, or India Code Gazette reference).
- `review_date`: ISO `YYYY-MM-DD` (cannot be in the future).
- `disagreement_status`: `"none"` | `"open"` | `"resolved"`.
- `adjudication_status`: `"not_required"` | `"pending_adjudication"` | `"adjudicated"`.
- `annotation_status`: `"PENDING_HUMAN_ANNOTATION"` | `"IN_REVIEW"` | `"APPROVED"` | `"REJECTED"` | `"ADJUDICATION_REQUIRED"`.

## 4. Programmatic Update & Audit Trail Verification
Use `load_annotation_dataset()`, `apply_annotation_update()`, `verify_annotation_audit_trail()`, and `save_annotation_dataset_atomic()` from `backend/eval/annotation_workflow.py` so every change appends a SHA-256 hash-chained `AnnotationAuditEvent` and writes atomically.
