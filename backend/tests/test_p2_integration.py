"""Integration tests for P2 query_planner inside POST /api/analyze."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

import app as app_module
from src.constants import RESEARCH_AID_NOTICE, TRANSITION_NOTICE
from src.schemas import AnalyzeResponse


def _case(cid: str, title: str, score: float = 0.03) -> dict[str, Any]:
    return {
        "case_id": cid,
        "case_title": title,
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
        "chunk_text": "Parity and investigation delay considered in bail order.",
        "rrf_score": score,
    }


def test_multi_angle_query_plans_executes_and_traces(monkeypatch: Any) -> None:
    retrieve_calls: list[tuple[str, Any]] = []
    audit_calls: list[int] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        retrieve_calls.append((query, filters))
        idx = len(retrieve_calls)
        return {
            "status": "ok",
            "query": query,
            "active_filters": filters or {},
            "count": 1,
            "results": [_case(f"c{idx}", f"Case {idx} vs State", score=0.03)],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synth(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "Based on the cases retrieved, parity and delay mattered [Case 1 vs State, Delhi High Court, 2023-05-10].",
            "cited_cases": ["Case 1 vs State"],
        }

    orig_audit = app_module.audit

    def _spy_audit(*args: Any, **kwargs: Any):
        audit_calls.append(1)
        return orig_audit(*args, **kwargs)

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synth)
    monkeypatch.setattr("app.audit", _spy_audit)

    client = TestClient(app_module.app)
    resp = client.post(
        "/api/analyze",
        json={"query": "Compare parity grounds and investigation delay in bail decisions."},
    )
    assert resp.status_code == 200
    assert len(retrieve_calls) == 2
    assert len(audit_calls) == 1

    body = resp.json()
    validated = AnalyzeResponse.model_validate(body)
    assert validated.disclaimer == RESEARCH_AID_NOTICE
    assert validated.statutory_notice == TRANSITION_NOTICE
    assert validated.agent_trace is not None
    assert len(validated.agent_trace.sub_queries_executed) == 2
    assert validated.agent_trace.retrieved_case_count == 2


def test_global_retrieval_budget_max_four_calls(monkeypatch: Any) -> None:
    retrieve_calls: list[str] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        retrieve_calls.append(query)
        # Return only 1 weak case on every call so evidence_critic triggers 1 retry max
        return {
            "status": "low_evidence",
            "query": query,
            "active_filters": filters or {},
            "count": 1,
            "results": [_case("c1", "Case 1 vs State", score=0.016)],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synth(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "Based on the cases retrieved, bail [Case 1 vs State, Delhi High Court, 2023-05-10].",
            "cited_cases": ["Case 1 vs State"],
        }

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synth)

    client = TestClient(app_module.app)
    resp = client.post(
        "/api/analyze",
        json={"query": "Compare parity, long incarceration, and investigation delay in bail"},
    )
    assert resp.status_code == 200
    # Max 3 initial planned subqueries + max 1 global corrective retry = 4 max
    assert len(retrieve_calls) <= 4
    trace = resp.json()["agent_trace"]
    assert trace["retry_fired"] is True
    assert len(trace["sub_queries_executed"]) == len(retrieve_calls)
