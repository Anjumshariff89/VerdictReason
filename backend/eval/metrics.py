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

    retry_uplift = compute_one_retry_uplift(records)
    abstention_precision = compute_abstention_precision(records)
    citation_recall = compute_citation_recall(records)
    latency_percentiles = compute_latency_percentiles(records, mode=mode)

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
        "abstention_precision": abstention_precision,
        "one_retry_uplift": retry_uplift,
        "citation_recall": citation_recall,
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
                **latency_percentiles,
            }
            if mode == "live"
            else {
                "retrieval_avg_ms": "N/A (mock mode)",
                "total_avg_ms": "N/A (mock mode)",
                "p50_total_ms": "N/A (mock mode)",
                "p95_total_ms": "N/A (mock mode)",
                **latency_percentiles,
            }
        ),
    }


def compute_one_retry_uplift(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Measure whether 1-retry changed top-k case IDs and separately track relevance gain/loss."""
    n = len(records)
    changed_count = 0
    improved_count = 0
    declined_count = 0
    per_query: list[dict[str, Any]] = []

    for rec in records:
        initial_ids = list(rec.get("initial_top_k_case_ids") or [])
        retry_ids = list(rec.get("retry_top_k_case_ids") or initial_ids)
        changed = bool(rec.get("corrective_retries")) and (set(initial_ids) != set(retry_ids))
        if changed:
            changed_count += 1
        delta = rec.get("retry_relevance_delta")
        if delta is not None:
            if delta > 0:
                improved_count += 1
            elif delta < 0:
                declined_count += 1
        per_query.append(
            {
                "query_id": rec.get("query_id"),
                "initial_top_k_case_ids": initial_ids,
                "retry_top_k_case_ids": retry_ids,
                "changed": changed,
            }
        )

    return {
        "query_count": n,
        "changed_count": changed_count,
        "changed_pct": round((changed_count / n) * 100.0, 2) if n else 0.0,
        "improved_count": improved_count,
        "declined_count": declined_count,
        "per_query": per_query,
    }


def compute_abstention_precision(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute abstention precision, recall, false abstentions (FP), and missed abstentions (FN)."""
    tp = fp = tn = fn = 0
    for rec in records:
        expected = bool(rec.get("expected_abstention"))
        actual = bool(rec.get("abstained"))
        if expected and actual:
            tp += 1
        elif not expected and actual:
            fp += 1
        elif not expected and not actual:
            tn += 1
        else:
            fn += 1

    precision = round((tp / (tp + fp)) * 100.0, 2) if (tp + fp) > 0 else "N/A"
    recall = round((tp / (tp + fn)) * 100.0, 2) if (tp + fn) > 0 else "N/A"
    return {
        "precision_pct": precision,
        "recall_pct": recall,
        "false_abstentions": fp,
        "missed_abstentions": fn,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def compute_citation_recall(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute citation recall and precision from expected vs emitted/retrieved citations."""
    expected_total = 0
    retrieved_total = 0
    correctly_cited = 0
    missing_total = 0
    invalid_total = 0

    for rec in records:
        expected = set(rec.get("expected_citations") or [])
        cited = list(rec.get("cited_case_ids") or [])
        valid_ids = set(rec.get("allowed_citations") or rec.get("retrieved_case_ids") or [])
        cited_set = set(cited)

        expected_total += len(expected)
        retrieved_total += len(cited)
        if expected:
            hits = expected & cited_set
            correctly_cited += len(hits)
            missing_total += len(expected - cited_set)
        if valid_ids:
            invalid_total += sum(1 for c in cited if c not in valid_ids)
        else:
            invalid_total += int(rec.get("invalid_citations", 0))

    recall = round((correctly_cited / expected_total) * 100.0, 2) if expected_total > 0 else "N/A"
    valid_cited = max(0, retrieved_total - invalid_total)
    precision = round((valid_cited / retrieved_total) * 100.0, 2) if retrieved_total > 0 else "N/A"
    return {
        "expected_citation_count": expected_total,
        "retrieved_citation_count": retrieved_total,
        "correctly_cited_expected": correctly_cited,
        "missing_expected_citations": missing_total,
        "invalid_or_fabricated_citations": invalid_total,
        "citation_recall_pct": recall,
        "citation_precision_pct": precision,
    }


def compute_latency_percentiles(records: list[dict[str, Any]], *, mode: str = "live") -> dict[str, Any]:
    """Compute p50/p95/p99 for retrieval, generation, and end-to-end (first-attempt vs retry-inclusive)."""
    if mode != "live":
        na = f"N/A ({mode} mode)"
        return {
            "sample_size": len(records),
            "mode": mode,
            "retrieval_p50_ms": na,
            "retrieval_p95_ms": na,
            "retrieval_p99_ms": na,
            "generation_p50_ms": na,
            "generation_p95_ms": na,
            "generation_p99_ms": na,
            "e2e_p50_ms": na,
            "e2e_p95_ms": na,
            "e2e_p99_ms": na,
            "first_attempt_p95_ms": na,
            "retry_inclusive_p95_ms": na,
        }
    ret = [float(r["retrieval_latency_ms"]) for r in records if r.get("retrieval_latency_ms") is not None]
    gen = [float(r["generation_latency_ms"]) for r in records if r.get("generation_latency_ms") is not None]
    e2e = [float(r["total_latency_ms"]) for r in records if r.get("total_latency_ms") is not None]
    first_only = [
        float(r["total_latency_ms"])
        for r in records
        if r.get("total_latency_ms") is not None and not r.get("corrective_retries")
    ]
    retry_inc = [
        float(r["total_latency_ms"])
        for r in records
        if r.get("total_latency_ms") is not None and r.get("corrective_retries")
    ]
    return {
        "sample_size": len(records),
        "mode": mode,
        "retrieval_p50_ms": percentile(ret, 50),
        "retrieval_p95_ms": percentile(ret, 95),
        "retrieval_p99_ms": percentile(ret, 99),
        "generation_p50_ms": percentile(gen, 50),
        "generation_p95_ms": percentile(gen, 95),
        "generation_p99_ms": percentile(gen, 99),
        "e2e_p50_ms": percentile(e2e, 50),
        "e2e_p95_ms": percentile(e2e, 95),
        "e2e_p99_ms": percentile(e2e, 99),
        "first_attempt_p95_ms": percentile(first_only, 95),
        "retry_inclusive_p95_ms": percentile(retry_inc, 95),
    }


def compute_retrieval_recall(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute retrieval recall over human-annotated expected_case_ids vs retrieved_case_ids."""
    expected_total = 0
    matched_total = 0
    for rec in records:
        expected = set(rec.get("expected_case_ids") or [])
        retrieved = set(rec.get("retrieved_case_ids") or [])
        expected_total += len(expected)
        if expected:
            matched_total += len(expected & retrieved)
    recall = round((matched_total / expected_total) * 100.0, 2) if expected_total > 0 else "N/A"
    return {
        "expected_case_count": expected_total,
        "matched_case_count": matched_total,
        "retrieval_recall_pct": recall,
    }


def compute_statutory_rejection_stats(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Track unverified statutory passage rejections across evaluation records."""
    rejected_total = sum(int(rec.get("rejected_unverified_statutory_count", 0)) for rec in records)
    queries_with_rejection = sum(
        1 for rec in records if int(rec.get("rejected_unverified_statutory_count", 0)) > 0
    )
    return {
        "query_count": len(records),
        "rejected_unverified_statutory_total": rejected_total,
        "queries_with_rejection": queries_with_rejection,
    }


def compute_dataset_completeness(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute annotation completeness for versioned evaluation datasets."""
    total = len(records)
    pending = sum(1 for r in records if r.get("annotation_status") == "PENDING_HUMAN_ANNOTATION")
    approved = sum(1 for r in records if r.get("annotation_status") == "APPROVED")
    annotated_gt = sum(
        1
        for r in records
        if bool(r.get("expected_case_ids")) or bool(r.get("expected_citations"))
    )
    completeness_pct = round((approved / total) * 100.0, 2) if total > 0 else 0.0
    return {
        "total_queries": total,
        "pending_human_annotation": pending,
        "approved_count": approved,
        "annotated_ground_truth_count": annotated_gt,
        "completeness_pct": completeness_pct,
    }
