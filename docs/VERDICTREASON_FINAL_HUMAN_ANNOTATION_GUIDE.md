# VerdictReason — Final Human Annotation Guide (`eval_queries.v2.jsonl`)

**Date:** `2026-12-21`
**Dataset:** `backend/eval/eval_queries.v2.jsonl` (`10` queries, `0/10` annotated)
**CSV Template:** `docs/VERDICTREASON_FINAL_HUMAN_ANNOTATION_TEMPLATE.csv`
**Validator:** `backend/eval/annotation_workflow.py`

1. Preserve `query_id` and `query` wording verbatim.
2. For `pure_judicial` and `mixed` queries, identify verifiable `expected_case_ids` and `expected_citations` from indexed `bail_judgment_chunks`.
3. For `pure_statutory` queries (while BSA corpus is unverified/undeployed) and `V2-Q10` (out-of-scope), confirm `expected_abstention=true` and `expected_case_ids=[]`.
4. Record annotator name, legal qualification, `evidence_references`, past/today ISO `review_date`, and disagreement status; validate via `apply_annotation_update()` and `verify_annotation_audit_trail()`.
