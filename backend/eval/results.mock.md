# VerdictReason Offline Ablation Benchmark (MOCK)

> **MOCK MODE:** Executed with deterministic fixtures (`--mock`). Metrics below verify harness mechanics only and must NOT be interpreted as live RAG performance.

## 1. Evaluation Objective
Measure whether VerdictReason's Bounded Agentic RAG (System B) improves citation ID integrity, abstention accuracy, and guardrail compliance over Vanilla Hybrid RAG (System A).

## 2. System A and System B Architecture
- **System A (Vanilla Hybrid RAG):** Raw Query → Hybrid RRF Retrieval → Gemini Synthesis (measurement-only post-hoc guardrail checks).
- **System B (Bounded Agentic RAG):** Raw Query → Pre-Guardrails → P0 Statutory Resolver → P2 Deterministic Query Planner (max 3) → Hybrid RRF → P1 Evidence Critic (max 1 retry) → Gemini Synthesis → P0 Auditor Gate (`finalize_response()`).

## 3. Dataset Description
- **Dataset Version:** `1.0.0` (`13` queries across 10 categories).

## 4. Evaluation Methodology
- **Execution Mode:** `mock` | **Timestamp:** `2026-12-19T13:54:20.724395+00:00` | **Git Commit:** `c5a4789`
- **Model Identifier:** `mock-deterministic-fixture`

## 5. Metric Definitions
- **Citation ID Integrity Rate:** `Verified emitted citation IDs / Total emitted citation IDs * 100` (`N/A` if denominator is 0). Measures ID existence in retrieved evidence only, not claim-level legal accuracy.
- **Abstention Performance:** Unanswerable/low-coverage correct abstention rates and answerable false-abstention rate.
- **Guardrail Pass Rate:** Runtime enforcement for System B vs post-hoc measurement-only checks for System A.

## 6. Comparative Results Table
| Metric | System A (Vanilla) | System B (Bounded Agentic) |
|---|---:|---:|
| Citation ID Integrity (%) | 92.31 | 100.0 |
| Guardrail Pass Rate (%) | 0.0 | 100.0 |
| Correct Abstention (Unanswerable %) | 33.33 | 66.67 |
| Correct Abstention (Low-Coverage %) | 0.0 | 100.0 |
| False Abstention (Answerable %) | 0.0 | 0.0 |
| Retrieval Calls (Total) | 13 | 16 |
| Corrective Retries | 0 | 1 |
| Fallbacks / API Errors | 0 / 0 | 0 / 0 |
| p50 Total Latency (ms) | N/A (mock mode) | N/A (mock mode) |
| p95 Total Latency (ms) | N/A (mock mode) | N/A (mock mode) |

## 7. Category-wise Findings
- **adversarial** (`n=2`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **crpc_bnss_transition** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **flight_risk_vs_delay** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **grant_vs_rejection** (`n=2`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **ipc_bns_transition** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **long_incarceration** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **low_coverage** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **out_of_scope** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **parity_vs_delay** (`n=1`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.
- **single_angle_answerable** (`n=2`): System A guardrail pass `0.0%`, System B guardrail pass `100.0%`.

## 8. Limitations
- Citation ID integrity measures identifier existence in retrieved passages rather than claim-level substantive legal entailment.
- Production statutory mapping table is currently unpopulated (`0.0.0-unpopulated`).

## 9. Conclusion
Mock harness run completed cleanly and verified metric aggregation, mode-tagged artifacts, and zero-credential execution.
