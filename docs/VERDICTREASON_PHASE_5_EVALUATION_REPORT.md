# VerdictReason — Phase 5 Human Evaluation Report

**Date:** `2026-12-20`
**Dataset:** `backend/eval/eval_queries.v2.jsonl` (`10` queries, `10/10` `PENDING_HUMAN_ANNOTATION`)

## Metric Status (Measured vs. Unavailable)
| Metric | Status | Reason |
| :--- | :--- | :--- |
| Retrieval Recall | `NOT_MEASURED` | `0/10` queries have human-annotated `expected_case_ids` (`PENDING_HUMAN_ANNOTATION`) + sandbox DNS isolation. |
| Citation Recall | `NOT_MEASURED` | `0/10` queries have human-annotated `expected_citations` (`PENDING_HUMAN_ANNOTATION`) + sandbox DNS isolation. |
| Abstention Precision (Live) | `NOT_MEASURED` | No live evaluation executed (`PENDING_HUMAN_ANNOTATION` + sandbox DNS isolation). |
| Latency (`p50`/`p95`/`p99` Live) | `NOT_MEASURED` | No live evaluation executed. |
| Failure Cases (Live) | `NOT_MEASURED` | No live evaluation executed. |

*Note: Synthetic/mock results are explicitly NOT substituted for live evaluation.*
