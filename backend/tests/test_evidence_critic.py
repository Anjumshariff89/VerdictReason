"""Tests for P1 evidence_critic, bounded 1-retry retrieval, abstention, and agent_trace."""

from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

import app as app_module
from src.constants import RESEARCH_AID_NOTICE, TRANSITION_NOTICE
from src.evidence_critic import evaluate_coverage, merge_passages, reformulate_query


def _case(
    case_id: str,
    title: str = "A vs State",
    score: float = 0.032,
    ipc: str = "420",
    chunk: str = "Bail rejected in cheating and fraud case due to tampering risk.",
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "case_title": title,
        "court": "Delhi High Court",
        "region": "Delhi",
        "date": "2023-05-10",
        "crime_type": "Cheating",
        "bail_type": "Regular",
        "bail_outcome": "Rejected",
        "bail_cancellation_case": False,
        "ipc_sections": ipc,
        "bns_mapped_sections": "Unknown",
        "bnss_mapped_sections": "Unknown",
        "special_laws": "Unknown",
        "prior_cases": "Unknown",
        "chunk_text": chunk,
        "rrf_score": score,
    }


def test_evaluate_coverage_and_merge_passages() -> None:
    sufficient = evaluate_coverage(
        "cheating fraud bail tampering",
        [_case("c1", score=0.033), _case("c2", "B vs State", score=0.025)],
    )
    assert sufficient.coverage_status == "sufficient"
    assert sufficient.unique_case_count == 2

    weak = evaluate_coverage(
        "cheating fraud bail",
        [_case("c1", score=0.025)],
    )
    assert weak.coverage_status == "weak"

    insufficient = evaluate_coverage(
        "maritime admiralty shipping",
        [_case("c1", score=0.005, ipc="Unknown", chunk="Completely procedural adjournment.")],
    )
    assert insufficient.coverage_status == "insufficient"

    merged = merge_passages(
        [_case("c1", score=0.02)],
        [_case("c1", score=0.04), _case("c2", "B vs State", score=0.03)],
        limit=6,
    )
    assert [m["case_id"] for m in merged] == ["c1", "c2"]
    assert merged[0]["rrf_score"] == 0.04


def test_sufficient_skips_retry(monkeypatch: Any) -> None:
    retrieve_calls: list[str] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        retrieve_calls.append(query)
        return {
            "status": "ok",
            "query": query,
            "active_filters": {},
            "count": 2,
            "results": [
                _case("c1", "A vs State", score=0.035),
                _case("c2", "B vs State", score=0.028),
            ],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synth(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "Based on the cases retrieved, tampering risk mattered [A vs State, Delhi High Court, 2023-05-10].",
            "cited_cases": ["A vs State"],
        }

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synth)

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "cheating bail tampering"})
    assert resp.status_code == 200
    assert len(retrieve_calls) == 1
    trace = resp.json()["agent_trace"]
    assert trace["retry_fired"] is False
    assert trace["retry_reason"] is None
    assert trace["coverage_status"] == "sufficient"
    assert trace["sub_queries_executed"] == ["cheating bail tampering"]
    assert trace["retrieved_case_count"] == 2
    assert trace["verified_citation_count"] == 1
    assert trace["guardrail_status"] == "passed"


def test_weak_triggers_exactly_one_retry_and_runs_auditor(monkeypatch: Any) -> None:
    retrieve_calls: list[str] = []
    audit_calls: list[int] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        retrieve_calls.append(query)
        if len(retrieve_calls) == 1:
            return {
                "status": "low_evidence",
                "query": query,
                "active_filters": {},
                "count": 1,
                "results": [_case("c1", "A vs State", score=0.025)],
                "no_match_message": None,
                "suggested_relaxations": [],
            }
        return {
            "status": "ok",
            "query": query,
            "active_filters": {},
            "count": 2,
            "results": [
                _case("c1", "A vs State", score=0.025),
                _case("c2", "B vs State", score=0.031),
            ],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synth(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "Based on the cases retrieved, cheating bail rejected [B vs State, Delhi High Court, 2023-05-10].",
            "cited_cases": ["B vs State"],
        }

    orig_audit = app_module.audit

    def _spy_audit(*args: Any, **kwargs: Any):
        audit_calls.append(1)
        return orig_audit(*args, **kwargs)

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synth)
    monkeypatch.setattr("app.audit", _spy_audit)

    raw_query = "What reasons do courts give for cheating bail under Sec. 420 IPC?"
    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": raw_query})
    assert resp.status_code == 200
    assert len(retrieve_calls) == 2
    assert retrieve_calls[0] == raw_query
    assert len(audit_calls) == 1

    trace = resp.json()["agent_trace"]
    assert trace["retry_fired"] is True
    assert trace["retry_reason"] == "weak_rrf_coverage"
    assert trace["coverage_status"] == "sufficient"
    assert len(trace["sub_queries_executed"]) == 2
    assert trace["retrieved_case_count"] == 2
    assert trace["verified_citation_count"] == 1


def test_insufficient_abstains_cleanly_with_notices_and_auditor(monkeypatch: Any) -> None:
    audit_calls: list[int] = []
    synth_calls: list[int] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        return {
            "status": "low_evidence",
            "query": query,
            "active_filters": {},
            "count": 1,
            "results": [
                _case(
                    "c1",
                    "Unrelated Case",
                    score=0.005,
                    ipc="420",
                    chunk="Unrelated procedural adjournment order.",
                )
            ],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synth(*args: Any, **kwargs: Any) -> dict[str, Any]:
        synth_calls.append(1)
        return {}

    orig_audit = app_module.audit

    def _spy_audit(*args: Any, **kwargs: Any):
        audit_calls.append(1)
        return orig_audit(*args, **kwargs)

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synth)
    monkeypatch.setattr("app.audit", _spy_audit)
    monkeypatch.setenv("AUDIT_HMAC_SECRET", "top-secret-hmac-value")

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "obscure maritime admiralty Sec. 420 IPC"})
    assert resp.status_code == 200
    assert len(synth_calls) == 0
    assert len(audit_calls) == 1

    body = resp.json()
    assert body["status"] == "abstained"
    assert body["thematic_summary"] is None
    assert body["cited_cases"] == []
    assert body["disclaimer"] == RESEARCH_AID_NOTICE
    assert body["statutory_notice"] == TRANSITION_NOTICE
    assert "insufficient retrieved cases" in body["no_match_message"].lower()

    trace = body["agent_trace"]
    assert trace["coverage_status"] == "insufficient"
    assert trace["guardrail_status"] == "abstained"
    assert trace["verified_citation_count"] == 0
    assert "top-secret-hmac-value" not in resp.text


def test_reformulate_query_never_mutates_input() -> None:
    original = "  What reasons do courts give for rejecting bail?  "
    out = reformulate_query(original)
    assert original == "  What reasons do courts give for rejecting bail?  "
    assert "rejecting" in out
    assert "bail" in out


def test_retry_wall_clock_guard_skips_retry_after_8s(monkeypatch: Any) -> None:
    retrieve_calls: list[str] = []
    ticks = iter([0.0, 9.0, 9.1, 9.2])

    monkeypatch.setattr("app.time.perf_counter", lambda: next(ticks, 9.5))

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        retrieve_calls.append(query)
        return {
            "status": "low_evidence",
            "query": query,
            "active_filters": {},
            "count": 1,
            "results": [_case("c1", "A vs State", score=0.025)],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _fake_synth(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "Based on the cases retrieved, cheating bail rejected [A vs State, Delhi High Court, 2023-05-10].",
            "cited_cases": ["A vs State"],
        }

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _fake_synth)

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "cheating bail"})
    assert resp.status_code == 200
    assert len(retrieve_calls) == 1
    assert resp.json()["agent_trace"]["retry_fired"] is False


def test_retry_failure_recovers_and_auditor_fallback_never_passed(monkeypatch: Any) -> None:
    retrieve_calls: list[str] = []

    def _fake_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        retrieve_calls.append(query)
        if len(retrieve_calls) == 2:
            raise TimeoutError("Retry RPC timeout")
        return {
            "status": "low_evidence",
            "query": query,
            "active_filters": {},
            "count": 1,
            "results": [_case("c1", "A vs State", score=0.025)],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _bad_synth(query: str, retrieval: dict[str, Any]) -> dict[str, Any]:
        return {
            "status": "ok",
            "thematic_summary": "75% of courts grant bail.",
            "cited_cases": ["Fake Case"],
        }

    monkeypatch.setattr("app.retrieve_judgments", _fake_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _bad_synth)

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "cheating bail"})
    assert resp.status_code == 200
    assert len(retrieve_calls) == 2
    body = resp.json()
    assert body["status"] == "fallback"
    trace = body["agent_trace"]
    assert trace["retry_fired"] is True
    assert trace["guardrail_status"] == "fallback"
    assert trace["guardrail_status"] != "passed"
    assert trace["verified_citation_count"] == 0
