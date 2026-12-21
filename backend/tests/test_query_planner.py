"""Unit tests for deterministic P2 query_planner, merging, and filter safety."""

from __future__ import annotations

from typing import Any

from src.constants import TRANSITION_NOTICE
from src.query_planner import (
    MAX_INITIAL_SUBQUERIES,
    execute_query_plan,
    merge_subquery_results,
    plan_queries,
)
from src.statutory_resolver.schemas import ResolvedMapping, StatutoryResolverResult


def _passage(
    case_id: str,
    chunk_id: str | None = None,
    score: float = 0.03,
    chunk_text: str = "Bail reasoning excerpt.",
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "case_id": case_id,
        "case_title": f"Case {case_id} vs State",
        "court": "Delhi High Court",
        "region": "Delhi",
        "date": "2023-05-10",
        "crime_type": "Fraud or Cheating",
        "bail_type": "Regular",
        "bail_outcome": "Rejected",
        "bail_cancellation_case": False,
        "ipc_sections": "420",
        "bns_mapped_sections": "Unknown",
        "bnss_mapped_sections": "Unknown",
        "special_laws": "Unknown",
        "prior_cases": "Unknown",
        "chunk_text": chunk_text,
        "rrf_score": score,
    }
    if chunk_id is not None:
        item["chunk_id"] = chunk_id
    return item


def test_single_focus_query_produces_one_subquery() -> None:
    raw = "Bail under IPC Section 420"
    plan = plan_queries(raw)
    assert plan.is_multi_angle is False
    assert len(plan.subqueries) == 1
    assert plan.subqueries[0].query == raw
    assert plan.subqueries[0].angle == "single_focus"


def test_grant_vs_rejection_decomposition_and_outcome_filters() -> None:
    raw = "Compare grounds for granting and rejecting bail under IPC Section 420."
    plan = plan_queries(raw)
    assert plan.is_multi_angle is True
    assert len(plan.subqueries) == 2
    assert plan.subqueries[0].filters["bail_outcome"] == "Granted"
    assert plan.subqueries[1].filters["bail_outcome"] == "Rejected"
    assert "IPC Section 420" in plan.subqueries[0].query or "420" in plan.subqueries[0].query
    assert raw == "Compare grounds for granting and rejecting bail under IPC Section 420."


def test_parity_vs_delay_decomposition() -> None:
    plan = plan_queries("Compare parity grounds and investigation delay in bail decisions.")
    assert plan.is_multi_angle is True
    assert len(plan.subqueries) == 2
    assert {sq.angle for sq in plan.subqueries} == {"parity", "delay"}


def test_long_incarceration_and_parity_decomposition() -> None:
    plan = plan_queries("How do long incarceration and parity influence bail decisions?")
    assert plan.is_multi_angle is True
    assert len(plan.subqueries) == 2
    assert {sq.angle for sq in plan.subqueries} == {"long_incarceration", "parity"}


def test_flight_risk_vs_delay_decomposition() -> None:
    plan = plan_queries("Compare flight-risk considerations with investigation delay in bail decisions.")
    assert plan.is_multi_angle is True
    assert len(plan.subqueries) == 2
    assert {sq.angle for sq in plan.subqueries} == {"flight_risk", "delay"}


def test_verified_statutory_transition_decomposition_and_unverified_preservation() -> None:
    verified_res = StatutoryResolverResult(
        detected_sections=["IPC 420"],
        normalized_ids=["IPC_420"],
        mappings=[
            ResolvedMapping(
                query_id="IPC_420",
                matched_id="IPC_420",
                match_level="exact",
                direction="forward",
                old_provision_id="IPC_420",
                new_provision_ids=["BNS_318"],
                status="modified",
                delta_notes="",
                source_reference="SYNTHETIC_REF",
                verification_date="2026-12-18",
                verification_status="human_verified",
            )
        ],
        transition_notice=TRANSITION_NOTICE,
        status="ok",
        data_version="0.0.0-synthetic",
    )
    plan_verified = plan_queries(
        "Compare bail under IPC 420 vs BNS 318",
        statutory_resolver_result=verified_res,
    )
    assert plan_verified.is_multi_angle is True
    assert len(plan_verified.subqueries) == 2
    assert any("IPC 420" in sq.query for sq in plan_verified.subqueries)
    assert any("BNS 318" in sq.query for sq in plan_verified.subqueries)

    unverified_res = StatutoryResolverResult(
        detected_sections=["IPC 420"],
        normalized_ids=["IPC_420"],
        mappings=[],
        unverified_ids=["IPC_420"],
        transition_notice=TRANSITION_NOTICE,
        status="ok",
        data_version="0.0.0-unpopulated",
    )
    plan_unverified = plan_queries(
        "Compare bail under IPC 420 and new law",
        statutory_resolver_result=unverified_res,
    )
    assert len(plan_unverified.subqueries) == 1
    assert "BNS 318" not in plan_unverified.subqueries[0].query


def test_max_three_subqueries_and_deterministic_ordering() -> None:
    raw = "Compare parity, long incarceration, investigation delay, and flight risk in bail"
    plan1 = plan_queries(raw)
    plan2 = plan_queries(raw)
    assert 1 <= len(plan1.subqueries) <= MAX_INITIAL_SUBQUERIES
    assert [s.query for s in plan1.subqueries] == [s.query for s in plan2.subqueries]


def test_supported_and_unsupported_metadata_filters() -> None:
    import pytest
    from src.retriever import FilterValidationError

    plan = plan_queries(
        "Bail under Section 420 IPC",
        base_filters={
            "crime_type": "Fraud or Cheating",
            "court": "Delhi High Court",
        },
    )
    filters = plan.subqueries[0].filters
    assert filters == {"crime_type": "Fraud or Cheating", "court": "Delhi High Court"}

    for bad_key, bad_val in [("year", "2024"), ("ipc_sections", "420"), ("unknown_col", "foo")]:
        with pytest.raises(FilterValidationError):
            plan_queries("Bail under Section 420 IPC", base_filters={bad_key: bad_val})


def test_chunk_level_dedup_case_id_fallback_and_provenance() -> None:
    sq1 = plan_queries("Compare parity and delay").subqueries[0]
    sq2 = plan_queries("Compare parity and delay").subqueries[1]

    # Different chunks from the same case_id must both be preserved when chunk_id differs
    p_c1_a = _passage("case_1", chunk_id="chk_1a", score=0.04, chunk_text="Chunk A")
    p_c1_b = _passage("case_1", chunk_id="chk_1b", score=0.03, chunk_text="Chunk B")
    # Same chunk_id across two subqueries deduplicates and accumulates provenance
    p_c1_a_dup = _passage("case_1", chunk_id="chk_1a", score=0.02, chunk_text="Chunk A")
    # Fallback when chunk_id is unavailable uses case_id
    p_no_chunk_1 = _passage("case_2", chunk_id=None, score=0.02)
    p_no_chunk_2 = _passage("case_2", chunk_id=None, score=0.01)

    merged1 = merge_subquery_results(
        [(sq1, [p_c1_a, p_no_chunk_1]), (sq2, [p_c1_a_dup, p_c1_b, p_no_chunk_2])],
        limit=6,
    )
    merged2 = merge_subquery_results(
        [(sq1, [p_c1_a, p_no_chunk_1]), (sq2, [p_c1_a_dup, p_c1_b, p_no_chunk_2])],
        limit=6,
    )
    assert [p["case_id"] for p in merged1.passages] == [p["case_id"] for p in merged2.passages]
    assert len(merged1.passages) == 3  # chk_1a, chk_1b, case_2
    assert len(merged1.provenance_by_key["chunk::chk_1a"]) == 2
    assert merged1.sub_queries_executed == [sq1.query, sq2.query]


def test_sequential_execution_respects_budget() -> None:
    calls: list[str] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        calls.append(query)
        return {"results": [_passage(f"c{len(calls)}", chunk_id=f"chk_{len(calls)}")]}

    plan = plan_queries("Compare parity grounds and investigation delay in bail decisions.")
    res = execute_query_plan(plan, retrieve_fn=_fake_retrieve, k=6)
    assert res.retrieval_call_count == 2
    assert calls == res.sub_queries_executed
