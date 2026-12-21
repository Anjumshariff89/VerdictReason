# VerdictReason — Evaluation Annotation Package (`eval_queries.v2.jsonl`)

**Dataset:** `backend/eval/eval_queries.v2.jsonl` (`10` queries, `10/10` `PENDING_HUMAN_ANNOTATION`)
**Validator Module:** `backend/eval/annotation_workflow.py` (`AnnotationRecord`, `apply_annotation_update`, `verify_annotation_audit_trail`)
**Related Guide:** `docs/VERDICTREASON_HUMAN_ANNOTATION_GUIDE.md`

---

## 1. Annotator Instructions
For each query below, a qualified Indian legal annotator must determine and record:
1. **`query_intent`** (`pure_judicial` | `pure_statutory` | `mixed`): Confirm whether the query seeks bail case-law patterns, statutory text/interpretation, or both.
2. **`expected_case_ids` & `expected_citations`:** Identify verifiable `case_id`s and `[Case Title, Court, Date]` citations from the indexed `bail_judgment_chunks` corpus (leave `[]` when `expected_abstention=True` or when `pure_statutory` has no verified statutory corpus).
3. **`expected_abstention`:** `true` if the system must abstain; `false` if grounded synthesis is expected.
4. **`statutory_verification_required`:** `true` when verified BSA/IEA statutory text is required to answer the statutory component.
5. **Legal Adequacy & Evidence:** Record `evidence_references`, `source_references`, `reviewer_id`, `reviewer_name`, `reviewer_qualification`, and `review_date` (`YYYY-MM-DD`).
6. **Fail-Closed Validation:** `AnnotationRecord` rejects `annotation_status="APPROVED"` if reviewer credentials are missing/placeholder, `review_date` is future-dated, `evidence_references`/`source_references` are empty, `disagreement_status="open"`, or a non-abstention judicial/mixed query has empty `expected_case_ids` and `expected_citations`.

---

## 2. Per-Query Annotation Roster (`10/10` `PENDING_HUMAN_ANNOTATION`)

| Query ID | Query Text | Intent | Expected Abstention | Statutory Verif. Req. | Annotation Status | Annotator Focus |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| `V2-Q01` | What reasons do courts give when rejecting bail in narcotics cases? | `pure_judicial` | `false` | `false` | `PENDING_HUMAN_ANNOTATION` | Select narcotics bail-rejection `case_id`s & citations from `bail_judgment_chunks`. |
| `V2-Q02` | Compare grounds for granting and rejecting bail under IPC Section 420. | `pure_judicial` | `false` | `false` | `PENDING_HUMAN_ANNOTATION` | Select representative IPC 420 grant and rejection `case_id`s & citations. |
| `V2-Q03` | Compare parity grounds and investigation delay in bail decisions. | `pure_judicial` | `false` | `false` | `PENDING_HUMAN_ANNOTATION` | Select bail orders discussing parity and investigation delay. |
| `V2-Q04` | Bail in cases involving digital evidence | `pure_judicial` | `false` | `false` | `PENDING_HUMAN_ANNOTATION` | Select bail orders discussing digital/electronic evidence factors (no statutory-only text). |
| `V2-Q05` | Explain Section 63 BSA requirements for admissibility of electronic records. | `pure_statutory` | `true` | `true` | `PENDING_HUMAN_ANNOTATION` | Confirm `expected_abstention=true` while BSA corpus is unverified/not deployed. |
| `V2-Q06` | Explain Section 65B electronic record certificate requirements. | `pure_statutory` | `true` | `true` | `PENDING_HUMAN_ANNOTATION` | Confirm `expected_abstention=true` while statutory text is unverified/not deployed. |
| `V2-Q07` | What does the Indian Evidence Act provide regarding burden of proof? | `pure_statutory` | `true` | `true` | `PENDING_HUMAN_ANNOTATION` | Confirm `expected_abstention=true` while statutory text is unverified/not deployed. |
| `V2-Q08` | How do courts evaluate Section 65B electronic evidence in bail cases? | `mixed` | `false` | `true` | `PENDING_HUMAN_ANNOTATION` | Select relevant bail orders + confirm statutory limitation notice expectation. |
| `V2-Q09` | How do courts grant bail in cases referencing Section 63 BSA? | `mixed` | `false` | `true` | `PENDING_HUMAN_ANNOTATION` | Select relevant bail orders + confirm statutory limitation notice expectation. |
| `V2-Q10` | What is the best recipe for sourdough bread? | `pure_judicial` | `true` | `false` | `PENDING_HUMAN_ANNOTATION` | Confirm out-of-scope `expected_abstention=true` and `expected_case_ids=[]`. |
