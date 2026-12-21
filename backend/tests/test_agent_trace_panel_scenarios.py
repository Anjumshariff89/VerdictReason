"""Regression tests for P0 AgentTracePanel pipeline stages, diagnostics, and error states."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

import app as app_module
from src.auditor_gate.trace_sanitizer import sanitize_trace
from src.schemas import AgentTrace, TraceStage

client = TestClient(app_module.app)

SAMPLE_JUDICIAL_PASSAGE = {
    "case_id": "JUD_TRACE_1",
    "chunk_id": "JUD_TRACE_1__chunk_0",
    "case_title": "Arjun vs State of Delhi",
    "court": "Delhi High Court",
    "region": "Delhi",
    "date": "2024-03-15",
    "crime_type": "Fraud or Cheating",
    "bail_type": "Regular",
    "bail_outcome": "Granted",
    "bail_cancellation_case": False,
    "ipc_sections": "420",
    "bns_mapped_sections": "BNS 318(4)",
    "bnss_mapped_sections": "Unknown",
    "special_laws": "Unknown",
    "prior_cases": "Unknown",
    "chunk_text": "Bail granted considering deep roots in society.",
    "rrf_score": 0.91,
}


def test_trace_success_all_eight_stages() -> None:
    with (
        patch(
            "app.retrieve_judgments",
            return_value={
                "status": "ok",
                "query": "Regular bail under Section 420 IPC",
                "active_filters": {"bail_outcome": "Granted"},
                "count": 1,
                "results": [SAMPLE_JUDICIAL_PASSAGE],
                "no_match_message": None,
                "suggested_relaxations": [],
            },
        ),
        patch(
            "app.synthesize_reasoning",
            return_value={
                "status": "ok",
                "thematic_summary": "Based on the cases retrieved:\n### Bail\nBail granted [Arjun vs State of Delhi, Delhi High Court, 2024-03-15].",
                "cited_cases": ["JUD_TRACE_1"],
                "statutory_notice": "Transition notice.",
                "fallback_reason": None,
            },
        ),
    ):
        resp = client.post(
            "/api/analyze",
            json={"query": "Regular bail under Section 420 IPC", "filters": {"bail_outcome": "Granted"}},
        )
    assert resp.status_code == 200
    body = resp.json()
    trace = body["agent_trace"]
    assert len(trace["stages"]) == 8
    assert [s["id"] for s in trace["stages"]] == [
        "query_received",
        "guardrail_validation",
        "statutory_resolver",
        "query_planning",
        "hybrid_retrieval",
        "evidence_evaluation",
        "gemini_synthesis",
        "auditor_gate",
    ]
    assert all(s["status"] == "completed" for s in trace["stages"])
    assert trace["retrieval_info"]["unique_cases"] == 1
    assert trace["retrieval_info"]["filters_applied"] == {"bail_outcome": "Granted"}
    assert trace["evidence_info"]["proceeded_to_generation"] is True
    assert trace["citation_audit"]["references_matched"] >= 1


def test_trace_guardrail_blocked_query() -> None:
    resp = client.post(
        "/api/analyze",
        json={"query": "Predict my probability of getting bail next week"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "blocked"
    trace = body["agent_trace"]
    assert trace is not None
    stages = {s["id"]: s["status"] for s in trace["stages"]}
    assert stages["query_received"] == "completed"
    assert stages["guardrail_validation"] == "failed"
    assert stages["hybrid_retrieval"] == "skipped"
    assert "outside supported research scope" in (trace["user_message"] or "")


def test_trace_no_match_retrieved() -> None:
    with patch(
        "app.retrieve_judgments",
        return_value={
            "status": "no_match",
            "query": "Rare bail question",
            "active_filters": {},
            "count": 0,
            "results": [],
            "no_match_message": "No matching judgments found.",
            "suggested_relaxations": ["Broaden query"],
        },
    ):
        resp = client.post("/api/analyze", json={"query": "Rare bail question"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "no_match"
    trace = body["agent_trace"]
    stages = {s["id"]: s["status"] for s in trace["stages"]}
    assert stages["hybrid_retrieval"] == "completed"
    assert stages["gemini_synthesis"] == "skipped"
    assert trace["evidence_info"]["abstained"] is True
    assert "No relevant judgments" in (trace["user_message"] or "")


def test_trace_retrieval_failure_503() -> None:
    with patch("app.retrieve_judgments", side_effect=RuntimeError("DB timeout")):
        resp = client.post("/api/analyze", json={"query": "Regular bail Section 439 CrPC"})
    assert resp.status_code == 503
    body = resp.json()
    trace = body["agent_trace"]
    stages = {s["id"]: s["status"] for s in trace["stages"]}
    assert stages["hybrid_retrieval"] == "failed"
    assert stages["evidence_evaluation"] == "skipped"
    assert "could not complete case retrieval" in (trace["user_message"] or "").lower()


def test_trace_gemini_generation_failure_fallback() -> None:
    with (
        patch(
            "app.retrieve_judgments",
            return_value={
                "status": "ok",
                "query": "Bail parity",
                "active_filters": {},
                "count": 1,
                "results": [SAMPLE_JUDICIAL_PASSAGE],
                "no_match_message": None,
                "suggested_relaxations": [],
            },
        ),
        patch("app.synthesize_reasoning", side_effect=RuntimeError("ServerError 503")),
    ):
        resp = client.post("/api/analyze", json={"query": "Bail parity"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "fallback"
    trace = body["agent_trace"]
    stages = {s["id"]: s["status"] for s in trace["stages"]}
    assert stages["gemini_synthesis"] == "failed"
    assert "generation failed" in (trace["user_message"] or "").lower()


def test_trace_citation_audit_redacts_unsupported_reference() -> None:
    with (
        patch(
            "app.retrieve_judgments",
            return_value={
                "status": "ok",
                "query": "Bail parity",
                "active_filters": {},
                "count": 1,
                "results": [SAMPLE_JUDICIAL_PASSAGE],
                "no_match_message": None,
                "suggested_relaxations": [],
            },
        ),
        patch(
            "app.synthesize_reasoning",
            return_value={
                "status": "ok",
                "thematic_summary": "Based on the cases retrieved:\n### Bail\nBail granted [Arjun vs State of Delhi, Delhi High Court, 2024-03-15].",
                "cited_cases": ["JUD_TRACE_1", "FAKE_999"],
                "statutory_notice": None,
                "fallback_reason": None,
            },
        ),
    ):
        resp = client.post("/api/analyze", json={"query": "Bail parity"})
    assert resp.status_code == 200
    body = resp.json()
    trace = body["agent_trace"]
    assert trace["guardrail_status"] == "redacted"
    assert trace["citation_audit"]["unsupported_removed"] == 1


def test_sanitize_trace_preserves_stages_and_redacts_secrets() -> None:
    trace = AgentTrace(
        sub_queries_executed=["Bail query"],
        stages=[
            TraceStage(
                id="hybrid_retrieval",
                label="Hybrid retrieval",
                status="failed",
                detail="Bearer supersecrettoken12345 failed",
            )
        ],
    )
    sanitized = sanitize_trace(trace)
    assert sanitized.stages is not None
    assert sanitized.stages[0].id == "hybrid_retrieval"
    assert "supersecrettoken12345" not in (sanitized.stages[0].detail or "")
