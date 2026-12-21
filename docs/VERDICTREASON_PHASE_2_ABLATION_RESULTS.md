# VerdictReason — Phase 2 Ablation Results (Mock Mode)

**Dataset:** `backend/eval/dataset.jsonl` (`13` queries, `dataset_version`: `1.0.0`)
**Execution Mode:** `mock` (`mock-deterministic-fixture`, offline deterministic fixtures)
**Pre-Phase 2 Baseline vs. Post-Phase 2 Comparison:**

## 1. System-Level Metrics

| Metric | Baseline System A | Post-Phase 2 System A | Baseline System B | Post-Phase 2 System B |
| :--- | :---: | :---: | :---: | :---: |
| `query_count` | 13 | 13 | 13 | 13 |
| `guardrail_pass_rate_pct` | 0.0% | 0.0% | 100.0% | 100.0% |
| `citation_id_integrity_rate_pct` | 92.31% | 92.31% | 100.0% | 100.0% |
| `emitted_citations` | 13 | 13 | 10 | 10 |
| `verified_citation_ids` | 12 | 12 | 10 | 10 |
| `abstentions` | 1 | 1 | 3 | 3 |
| `correct_abstention_unanswerable_pct` | 33.33% | 33.33% | 66.67% | 66.67% |
| `correct_abstention_low_coverage_pct` | 0.0% | 0.0% | 100.0% | 100.0% |
| `false_abstention_answerable_pct` | 0.0% | 0.0% | 0.0% | 0.0% |
| `retrieval_calls` | 13 | 13 | 16 | 16 |
| `planned_subqueries` | 13 | 13 | 15 | 15 |
| `corrective_retries` | 0 | 0 | 1 | 1 |

## 2. Newly Added Phase 2 Metrics (Post-Phase 2 Mock Run)

| Metric | System A | System B |
| :--- | :---: | :---: |
| `abstention_precision.precision_pct` | 100.0% | 100.0% |
| `abstention_precision.recall_pct` | 25.0% | 75.0% |
| `abstention_precision.false_abstentions` | 0 | 0 |
| `abstention_precision.missed_abstentions` | 3 | 1 |
| `one_retry_uplift.changed_count` | 0 (0.0%) | 0 (0.0%) |
| `citation_recall.retrieved_citation_count` | 13 | 10 |
| `citation_recall.invalid_or_fabricated_citations` | 1 | 0 |
| `citation_recall.citation_precision_pct` | 92.31% | 100.0% |
| `latency_ms` percentiles | `N/A (mock mode)` | `N/A (mock mode)` |

## 3. Notes on Mock Mode
- Mock mode uses deterministic fixtures (`_mock_retrieve`, `_mock_synthesize`), so wall-clock latency percentiles (`retrieval_p50_ms`, `retrieval_p95_ms`, `generation_p50_ms`, `generation_p95_ms`, `e2e_p50_ms`, `e2e_p95_ms`, `first_attempt_p95_ms`, `retry_inclusive_p95_ms`) are explicitly reported as `"N/A (mock mode)"` to preserve deterministic reproducibility.
- Live latency percentiles are computed automatically when `run_ablation.py --live` is executed with live Supabase/Gemini credentials.
