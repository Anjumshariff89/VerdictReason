"""Deterministic query planner, sequential executor, and cross-query RRF merger."""

from __future__ import annotations

import time
from typing import Any, Callable

from src.evidence_classifier import classify_evidence_query
from src.query_planner.rules import (
    ANGLE_PATTERNS,
    COMPARE_RE,
    GRANT_RE,
    REJECT_RE,
    extract_context_terms,
    sanitize_supported_filters,
)
from src.query_planner.schemas import (
    MergedRetrievalResult,
    PassageProvenance,
    PlannedSubquery,
    QueryPlan,
)
from src.retriever import validate_metadata_filters
from src.statutory_resolver.schemas import StatutoryResolverResult

MAX_INITIAL_SUBQUERIES = 3
FUSION_K = 60


def _format_provision_id(pid: str) -> str:
    return pid.replace("_", " ").strip()


def plan_queries(
    raw_query: str,
    statutory_resolver_result: StatutoryResolverResult | None = None,
    base_filters: dict[str, Any] | None = None,
) -> QueryPlan:
    """Deterministically plan 1 to 3 focused subqueries from raw_query and P0 resolver."""
    validated_base = validate_metadata_filters(base_filters)
    sanitized_base = sanitize_supported_filters(validated_base)
    context = extract_context_terms(raw_query)

    # Rule B: Grant vs Rejection comparison
    has_grant = bool(GRANT_RE.search(raw_query))
    has_reject = bool(REJECT_RE.search(raw_query))
    if has_grant and has_reject:
        grant_filters = dict(sanitized_base)
        reject_filters = dict(sanitized_base)
        if "bail_outcome" not in sanitized_base:
            grant_filters["bail_outcome"] = "Granted"
            reject_filters["bail_outcome"] = "Rejected"
        subqueries = [
            PlannedSubquery(
                query=f"{context} grounds reasoning bail granted".strip(),
                angle="bail_granted",
                filters=grant_filters,
            ),
            PlannedSubquery(
                query=f"{context} grounds reasoning bail rejected".strip(),
                angle="bail_rejected",
                filters=reject_filters,
            ),
        ]
        return QueryPlan(
            raw_query=raw_query,
            is_multi_angle=True,
            plan_reason="grant_vs_rejection",
            subqueries=subqueries[:MAX_INITIAL_SUBQUERIES],
        )

    # Rule C / D / E: Multi-angle legal concepts (parity, long incarceration, delay, flight risk)
    matched_angles: list[tuple[str, str]] = []
    for angle_name, pattern, angle_phrase in ANGLE_PATTERNS:
        if pattern.search(raw_query):
            matched_angles.append((angle_name, angle_phrase))

    if len(matched_angles) >= 2:
        subqueries = [
            PlannedSubquery(
                query=f"{angle_phrase} {context}".strip(),
                angle=angle_name,
                filters=dict(sanitized_base),
            )
            for angle_name, angle_phrase in matched_angles[:MAX_INITIAL_SUBQUERIES]
        ]
        return QueryPlan(
            raw_query=raw_query,
            is_multi_angle=True,
            plan_reason="multi_angle_concepts",
            subqueries=subqueries,
        )

    # Rule F: Verified statutory transition comparisons (only using human_verified mappings)
    if (
        statutory_resolver_result
        and statutory_resolver_result.mappings
        and (
            COMPARE_RE.search(raw_query)
            or len(statutory_resolver_result.normalized_ids) >= 2
            or len(statutory_resolver_result.mappings) >= 1
        )
    ):
        verified_old: list[str] = []
        verified_new: list[str] = []
        for m in statutory_resolver_result.mappings:
            old_str = _format_provision_id(m.old_provision_id)
            if old_str not in verified_old:
                verified_old.append(old_str)
            for nid in m.new_provision_ids:
                new_str = _format_provision_id(nid)
                if new_str not in verified_new:
                    verified_new.append(new_str)

        if verified_old and verified_new and (
            COMPARE_RE.search(raw_query) or len(statutory_resolver_result.normalized_ids) >= 2
        ):
            subqueries = [
                PlannedSubquery(
                    query=f"{' '.join(verified_old)} {context}".strip(),
                    angle="statutory_old",
                    filters=dict(sanitized_base),
                ),
                PlannedSubquery(
                    query=f"{' '.join(verified_new)} {context}".strip(),
                    angle="statutory_new",
                    filters=dict(sanitized_base),
                ),
            ]
            return QueryPlan(
                raw_query=raw_query,
                is_multi_angle=True,
                plan_reason="verified_statutory_transition",
                subqueries=subqueries[:MAX_INITIAL_SUBQUERIES],
            )

    # Rule G: Evidence-law multi-issue / IEA-BSA decomposition (bounded to MAX_INITIAL_SUBQUERIES)
    ev_class = classify_evidence_query(raw_query, statutory_resolver_result)
    if ev_class.is_evidence_query and (
        len(ev_class.evidence_topics) >= 2
        or (ev_class.has_historical_iea and ev_class.has_bsa_reference)
    ):
        ev_subqueries: list[PlannedSubquery] = []
        if len(ev_class.evidence_topics) >= 2:
            for topic_name, focus_phrase in zip(
                ev_class.evidence_topics[:MAX_INITIAL_SUBQUERIES],
                ev_class.retrieval_focus_terms[:MAX_INITIAL_SUBQUERIES],
            ):
                ev_subqueries.append(
                    PlannedSubquery(
                        query=f"{focus_phrase} {context}".strip(),
                        angle=topic_name,
                        filters=dict(sanitized_base),
                    )
                )
        else:
            ev_subqueries.append(
                PlannedSubquery(
                    query=f"Indian Evidence Act IEA {context}".strip(),
                    angle="historical_iea",
                    filters=dict(sanitized_base),
                )
            )
            ev_subqueries.append(
                PlannedSubquery(
                    query=f"Bharatiya Sakshya Adhiniyam BSA {context}".strip(),
                    angle="bsa_evidence",
                    filters=dict(sanitized_base),
                )
            )
        return QueryPlan(
            raw_query=raw_query,
            is_multi_angle=True,
            plan_reason="evidence_multi_issue",
            subqueries=ev_subqueries[:MAX_INITIAL_SUBQUERIES],
        )

    # Rule A: Single-focus query (no unnecessary decomposition)
    return QueryPlan(
        raw_query=raw_query,
        is_multi_angle=False,
        plan_reason="single_focus",
        subqueries=[
            PlannedSubquery(
                query=raw_query,
                angle="single_focus",
                filters=dict(sanitized_base),
            )
        ],
    )


def _passage_dedup_key(passage: dict[str, Any]) -> str:
    """Deduplicate primarily by unique chunk ID; fall back to case_id."""
    chunk_id = str(passage.get("chunk_id") or passage.get("id") or "").strip()
    if chunk_id:
        return f"chunk::{chunk_id}"
    case_id = str(passage.get("case_id") or "").strip()
    if case_id:
        return f"case::{case_id}"
    return f"text::{str(passage.get('chunk_text') or '')[:80]}"


def merge_subquery_results(
    subquery_batches: list[tuple[PlannedSubquery, list[dict[str, Any]]]],
    limit: int = 8,
) -> MergedRetrievalResult:
    """Deterministically fuse passages across subqueries using cross-query rank fusion (RRF)."""
    by_key: dict[str, dict[str, Any]] = {}
    fusion_scores: dict[str, float] = {}
    min_ranks: dict[str, int] = {}
    first_seen: dict[str, int] = {}
    provenance_by_key: dict[str, list[PassageProvenance]] = {}
    sub_queries_executed: list[str] = []

    seen_idx = 0
    for sq, passages in subquery_batches:
        sub_queries_executed.append(sq.query)
        for rank_idx, passage in enumerate(passages, start=1):
            key = _passage_dedup_key(passage)
            score_contrib = 1.0 / (FUSION_K + rank_idx)
            fusion_scores[key] = fusion_scores.get(key, 0.0) + score_contrib
            min_ranks[key] = min(min_ranks.get(key, rank_idx), rank_idx)

            if key not in by_key:
                by_key[key] = dict(passage)
                first_seen[key] = seen_idx
                seen_idx += 1

            provenance_by_key.setdefault(key, []).append(
                PassageProvenance(
                    subquery=sq.query,
                    angle=sq.angle,
                    rank=rank_idx,
                    rrf_score=float(passage.get("rrf_score") or 0.0),
                )
            )

    sorted_keys = sorted(
        by_key.keys(),
        key=lambda k: (-fusion_scores[k], min_ranks[k], first_seen[k]),
    )
    merged_passages = [by_key[k] for k in sorted_keys[:limit]]

    return MergedRetrievalResult(
        passages=merged_passages,
        provenance_by_key=provenance_by_key,
        sub_queries_executed=sub_queries_executed,
        retrieval_call_count=len(subquery_batches),
    )


def execute_query_plan(
    plan: QueryPlan,
    retrieve_fn: Callable[..., dict[str, Any]],
    k: int = 6,
    t_start: float | None = None,
    time_budget_seconds: float = 8.0,
) -> MergedRetrievalResult:
    """Execute planned subqueries sequentially within time budget and fuse results."""
    batches: list[tuple[PlannedSubquery, list[dict[str, Any]]]] = []
    start_time = t_start if t_start is not None else time.perf_counter()

    for idx, sq in enumerate(plan.subqueries[:MAX_INITIAL_SUBQUERIES]):
        if idx > 0 and (time.perf_counter() - start_time) >= time_budget_seconds:
            break
        res = retrieve_fn(
            query=sq.query,
            filters=sq.filters or None,
            k=k,
        )
        passages = list(res.get("results") or [])
        batches.append((sq, passages))

    return merge_subquery_results(batches, limit=k)
