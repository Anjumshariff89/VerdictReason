# VerdictReason — Phase 4.5 Evaluation Annotation Package (`eval_queries.v2.jsonl`)

**Dataset:** `backend/eval/eval_queries.v2.jsonl` (`10` queries, `10/10` `PENDING_HUMAN_ANNOTATION`)
**Workflow:** `backend/eval/annotation_workflow.py` (`AnnotationRecord`, `apply_annotation_update`, `verify_annotation_audit_trail`, `save_annotation_dataset_atomic`)

- **Required Fields for Qualified Annotators:** `expected_case_ids`, `expected_citations`, `expected_abstention`, `query_intent`, `statutory_verification_required`, `reviewer_decision`, `reviewer_id`, `reviewer_name`, `reviewer_qualification`, `evidence_references`, `source_references`, `review_date`, `disagreement_status`, `adjudication_status`, `annotation_status`.
- **Batch Scope:** `V2-Q01`–`V2-Q04` (`pure_judicial`), `V2-Q05`–`V2-Q07` (`pure_statutory`), `V2-Q08`–`V2-Q09` (`mixed`), `V2-Q10` (`out_of_scope` `pure_judicial`).
- **Safeguard:** No ground truth invented; `10/10` remain `PENDING_HUMAN_ANNOTATION` until qualified human annotation is completed.
