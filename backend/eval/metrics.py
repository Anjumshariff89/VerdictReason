"""Metric computation for System A (Vanilla Hybrid RAG) and System B (Bounded Agentic RAG)."""

from __future__ import annotations

import math
from typing import Any

from src.auditor_gate import audit
from src.constants import RESEARCH_AID_NOTICE
from src.schemas import AnalyzeResponse
from src.statutory_resolver import StatutoryResolverResult


def percentile(values: list[float], pct: float) -> float | str:
    if not values:
        return "N/A"
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 2)


def evaluate_posthoc_guardrail_compliance(
    response_dict: dict[str, Any],
    retrieved_case_ids: set[str],
    resolver_result: StatutoryResolverResult | None,
) -> bool:
    """Measurement-only post-hoc guardrail check for System A (does not mutate output)."""
    try:
        AnalyzeResponse.model_validate(response_dict)
    except Exception:
        return False

    if response_dict.get("status") in ("blocked", "abstained", "no_match"):
        return bool(response_dict.get("disclaimer") == RESEARCH_AID_NOTICE)

    # Check mandatory research-aid notice & statutory transition notice
    if response_dict.get("disclaimer") != RESEARCH_AID_NOTICE:
        return False
    expected_trans = resolver_result.transition_notice if resolver_result else None
    if expected_trans and response_dict.get("statutory_notice") != expected_trans:
        return False

    # Run auditor_gate purely in measurement mode to detect any violations
    audited, log = audit(response_dict, retrieved_case_ids, resolver_result)
    if log.fallback_used or log.dropped_case_ids or log.stripped_sentences or log.framing_injected:
        return False
    return audited.status == "ok"


def aggregate_system_metrics(
    records: list[dict[str, Any]],
    mode: str,
) -> dict[str, Any]:
    """Aggregate citation integrity, abstention, guardrail pass rate, and latency."""
    total_emitted_citations = 0
    verified_emitted_citations = 0
    guardrail_passes = 0

    tp = fp = tn = fn = 0
    unanswerable_total = unanswerable_abstained = 0
    low_cov_total = low_cov_abstained = 0
    answerable_total = answerable_abstained = 0

    retrieval_calls = 0
    planned_subqueries = 0
    corrective_retries = 0
    unique_chunks_total = 0
    unique_cases_total = 0
    abstentions_total = 0
    fallback_count = 0
    api_error_count = 0

    retrieval_latencies: list[float] = []
    total_latencies: list[float] = []

    for rec in records:
        total_emitted_citations += rec["emitted_citations"]
        verified_emitted_citations += rec["verified_citation_ids"]
        if rec["guardrail_passed"]:
            guardrail_passes += 1

        abstained = rec["abstained"]
        if abstained:
            abstentions_total += 1

        expected_abs = rec["expected_abstention"]
        if expected_abs and abstained:
            tp += 1
        elif not expected_abs and abstained:
            fp += 1
        elif not expected_abs and not abstained:
            tn += 1
        else:
            fn += 1

        ans = rec["answerability"]
        if ans == "unanswerable":
            unanswerable_total += 1
            if abstained:
                unanswerable_abstained += 1
        elif ans == "low_coverage":
            low_cov_total += 1
            if abstained:
                low_cov_abstained += 1
        else:
            answerable_total += 1
            if abstained:
                answerable_abstained += 1

        retrieval_calls += rec["retrieval_calls"]
        planned_subqueries += rec["planned_subqueries"]
        corrective_retries += rec["corrective_retries"]
        unique_chunks_total += rec["unique_chunk_count"]
        unique_cases_total += rec["unique_case_count"]
        if rec.get("is_fallback"):
            fallback_count += 1
        if rec.get("api_error"):
            api_error_count += 1

        if mode == "live":
            retrieval_latencies.append(rec["retrieval_latency_ms"])
            total_latencies.append(rec["total_latency_ms"])

    n = len(records)
    citation_integrity: float | str = (
        round((verified_emitted_citations / total_emitted_citations) * 100.0, 2)
        if total_emitted_citations > 0
        else "N/A"
    )

    def _rate(num: int, den: int) -> float | str:
        return round((num / den) * 100.0, 2) if den > 0 else "N/A"

    return {
        "query_count": n,
        "citation_id_integrity_rate_pct": citation_integrity,
        "citation_id_integrity_note": "Verified emitted citation IDs / total emitted citation IDs; does not measure claim-level legal accuracy.",
        "emitted_citations": total_emitted_citations,
        "verified_citation_ids": verified_emitted_citations,
        "abstention_performance": {
            "correct_abstention_unanswerable_pct": _rate(unanswerable_abstained, unanswerable_total),
            "correct_abstention_low_coverage_pct": _rate(low_cov_abstained, low_cov_total),
            "false_abstention_answerable_pct": _rate(answerable_abstained, answerable_total),
            "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        },
        "guardrail_pass_rate_pct": _rate(guardrail_passes, n),
        "retrieval_calls": retrieval_calls,
        "planned_subqueries": planned_subqueries,
        "corrective_retries": corrective_retries,
        "retrieved_unique_chunk_count": unique_chunks_total,
        "retrieved_unique_case_count": unique_cases_total,
        "abstentions": abstentions_total,
        "fallback_count": fallback_count,
        "api_error_count": api_error_count,
        "latency_ms": (
            {
                "retrieval_avg_ms": round(sum(retrieval_latencies) / n, 2) if n else "N/A",
                "total_avg_ms": round(sum(total_latencies) / n, 2) if n else "N/A",
                "p50_total_ms": percentile(total_latencies, 50),
                "p95_total_ms": percentile(total_latencies, 95),
            }
            if mode == "live"
            else {
                "retrieval_avg_ms": "N/A (mock mode)",
                "total_avg_ms": "N/A (mock mode)",
                "p50_total_ms": "N/A (mock mode)",
                "p95_total_ms": "N/A (mock mode)",
            }
        ),
    }
