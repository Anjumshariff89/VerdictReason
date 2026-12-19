"""Phase 3 integration tests for statutory_resolver + auditor_gate in POST /api/analyze."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

import app as app_module
from src.constants import RESEARCH_AID_NOTICE, TRANSITION_NOTICE
from src.schemas import AnalyzeResponse


def _sample_case(case_id: str = "case_101") -> dict[str, Any]:
    return {
        "case_id": case_id,
        "case_title": "Ramesh vs State of Delhi",
        "court": "Delhi High Court",
        "region": "Delhi",
        "date": "2023-08-14",
        "crime_type": "Cheating",
        "bail_type": "Regular",
        "bail_outcome": "Rejected",
        "bail_cancellation_case": False,
        "ipc_sections": "420",
        "bns_mapped_sections": "Unknown",
        "bnss_mapped_sections": "Unknown",
        "special_laws": "Unknown",
        "prior_cases": "Unknown",
        "chunk_text": "Bail rejected considering risk of tampering with witnesses.",
        "rrf_score": 0.88,
    }


def test_analyze_runs_auditor_and_preserves_raw_query(monkeypatch: Any) -> None:
    captured_queries: list[str] = []
    audit_calls: list[int] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        captured_queries.append(query)
        return {
            "status": "ok",
            "query": query,
            "active_filters": filters or {},
            "count": 1,
            "results": [_sample_case("case_101")],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synthesize(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": (
                "Courts rejected bail in 80% of cases. "
                "Tampering risk was noted [Ramesh vs State of Delhi, Delhi High Court, 2023-08-14]."
            ),
            "cited_cases": ["Ramesh vs State of Delhi", "Hallucinated Case"],
            "statutory_notice": "LLM invented notice",
        }

    orig_audit = app_module.audit

    def _spy_audit(*args: Any, **kwargs: Any):
        audit_calls.append(1)
        return orig_audit(*args, **kwargs)

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synthesize)
    monkeypatch.setattr("app.audit", _spy_audit)

    raw_query = "  Bail under Sec. 420 IPC   with witness tampering?  "
    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": raw_query})
    assert resp.status_code == 200
    assert len(audit_calls) == 1
    assert captured_queries[0] == raw_query
    assert len(captured_queries) <= 2

    body = resp.json()
    assert "audit_log" not in body
    validated = AnalyzeResponse.model_validate(body)
    assert validated.disclaimer == RESEARCH_AID_NOTICE
    assert validated.statutory_notice == TRANSITION_NOTICE
    assert "80%" not in (validated.thematic_summary or "")
    assert (validated.thematic_summary or "").startswith("Based on the cases retrieved,")
    assert validated.cited_cases == ["Ramesh vs State of Delhi"]


def test_analyze_gemini_exception_routes_through_auditor_safe_fallback(monkeypatch: Any) -> None:
    audit_calls: list[int] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        return {
            "status": "ok",
            "query": query,
            "active_filters": {},
            "count": 1,
            "results": [_sample_case("case_101")],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _boom_synthesize(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise TimeoutError("Gemini timed out")

    orig_audit = app_module.audit

    def _spy_audit(*args: Any, **kwargs: Any):
        audit_calls.append(1)
        return orig_audit(*args, **kwargs)

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _boom_synthesize)
    monkeypatch.setattr("app.audit", _spy_audit)

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "Bail under Section 438 CrPC"})
    assert resp.status_code == 200
    assert len(audit_calls) == 1
    body = resp.json()
    assert "audit_log" not in body
    assert body["status"] == "fallback"
    assert body["disclaimer"] == RESEARCH_AID_NOTICE
    assert body["statutory_notice"] == TRANSITION_NOTICE


def test_analyze_auditor_exception_returns_safe_fallback(monkeypatch: Any) -> None:
    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        return {
            "status": "ok",
            "query": query,
            "active_filters": {},
            "count": 1,
            "results": [_sample_case("case_101")],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synthesize(*args: Any, **kwargs: Any) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "Based on the cases retrieved, valid reasoning.",
            "cited_cases": [],
        }

    def _boom_audit(*args: Any, **kwargs: Any):
        raise RuntimeError("unexpected auditor failure")

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synthesize)
    monkeypatch.setattr("app.audit", _boom_audit)

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "Bail in narcotics cases"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "fallback"
    assert body["disclaimer"] == RESEARCH_AID_NOTICE
    assert body["fallback_reason"] == "AUDITOR_INTERNAL_ERROR"


def test_structural_single_choke_point_in_app_py() -> None:
    app_path = Path(app_module.__file__).resolve()
    tree = ast.parse(app_path.read_text(encoding="utf-8"))

    analyze_fn = None
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "analyze_endpoint":
            analyze_fn = node
            break
    assert analyze_fn is not None

    calls = [
        n.func.id
        for n in ast.walk(analyze_fn)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    ]
    assert "synthesize_reasoning" in calls
    assert "finalize_response" in calls
    assert "AnalyzeResponse" in AnalyzeResponse.model_json_schema()["title"]
    assert "audit_log" not in AnalyzeResponse.model_json_schema()["properties"]
