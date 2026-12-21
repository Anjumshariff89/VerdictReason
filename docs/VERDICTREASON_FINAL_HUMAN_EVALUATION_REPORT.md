# VerdictReason — Final Human Evaluation Report

**Execution Date:** `2026-12-21`
**Dataset:** `backend/eval/eval_queries.v2.jsonl` (`10` queries)
**Annotation Completion:** `0/10` (`10/10` `PENDING_HUMAN_ANNOTATION`)

---

## 1. Metric Definitions & Measurement Status
| Metric | Definition / Formula | Unit / Sample | Measured Value |
| :--- | :--- | :--- | :--- |
| Retrieval Recall | `len(expected_case_ids & retrieved_case_ids) / len(expected_case_ids)` | Query / `10` | `NOT_MEASURED` (`0/10` annotated + DNS blocked) |
| Relevant-Source Recall | Verified retrieved sources / expected relevant sources | Query / `10` | `NOT_MEASURED` |
| Citation Recall | `correctly_cited_expected / expected_citation_count` | Citation / `10` | `NOT_MEASURED` |
| Citation Accuracy | `(retrieved_citation_count - invalid_or_fabricated) / retrieved_citation_count` | Citation / `10` | `NOT_MEASURED` |
| Section-Level Accuracy | Correctly grounded statutory sections / expected sections | Query / `10` | `NOT_MEASURED` |
| Abstention Precision | `TP / (TP + FP)` on `expected_abstention` vs `abstained` | Query / `10` | `NOT_MEASURED` (live) |
| Unsupported-Answer Rate | Unverified/unsupported answers / total answers | Query / `10` | `NOT_MEASURED` (live) |
| Retrieval & E2E Latency (`p50`, `p95`, `p99`) | Nearest-rank percentile of live ms timings | Query / `10` | `NOT_MEASURED` (live) |

*Limitations: Synthetic/mock ablation results (`eval/run_ablation.py --mock`, 13 queries) are NOT substituted for live evaluation.*
