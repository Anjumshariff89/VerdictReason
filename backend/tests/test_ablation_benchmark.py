"""Unit tests for the offline ablation benchmark harness (Module 2, 3, 4)."""

from __future__ import annotations

import json
from pathlib import Path

from eval.metrics import aggregate_system_metrics, evaluate_posthoc_guardrail_compliance
from eval.run_ablation import run_ablation
from src.constants import RESEARCH_AID_NOTICE
from src.statutory_resolver.schemas import StatutoryResolverResult


def test_zero_citation_denominator_returns_na() -> None:
    metrics = aggregate_system_metrics(
        [
            {
                "query_id": "Q1",
                "category": "out_of_scope",
                "answerability": "unanswerable",
                "expected_abstention": True,
                "abstained": True,
                "emitted_citations": 0,
                "verified_citation_ids": 0,
                "guardrail_passed": True,
                "retrieval_calls": 1,
                "planned_subqueries": 1,
                "corrective_retries": 0,
                "unique_chunk_count": 0,
                "unique_case_count": 0,
                "retrieval_latency_ms": 10.0,
                "total_latency_ms": 20.0,
            }
        ],
        mode="mock",
    )
    assert metrics["citation_id_integrity_rate_pct"] == "N/A"
    assert metrics["latency_ms"]["p50_total_ms"] == "N/A (mock mode)"
    assert metrics["abstention_performance"]["confusion_matrix"] == {
        "tp": 1,
        "fp": 0,
        "tn": 0,
        "fn": 0,
    }


def test_posthoc_guardrail_measurement_distinguishes_non_compliant() -> None:
    res = StatutoryResolverResult(transition_notice=None, status="no_match", data_version="0.0.0")
    non_compliant = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": "75% of courts grant bail.",
        "cited_cases": [],
        "retrieved_cases": [],
        "active_filters": {},
        "disclaimer": None,
    }
    assert evaluate_posthoc_guardrail_compliance(non_compliant, set(), res) is False

    compliant = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": "Based on the cases retrieved, tampering risk mattered.",
        "cited_cases": [],
        "retrieved_cases": [],
        "active_filters": {},
        "disclaimer": RESEARCH_AID_NOTICE,
    }
    assert evaluate_posthoc_guardrail_compliance(compliant, set(), res) is True


def test_mock_ablation_writes_mode_tagged_artifacts_without_credentials(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    # Create a dummy live artifact to verify mock mode does not overwrite live artifacts
    live_sentinel = tmp_path / "results.live.json"
    live_sentinel.write_text('{"sentinel": true}', encoding="utf-8")

    report = run_ablation(mode="mock", output_dir=tmp_path)
    assert report["execution_mode"] == "mock"
    assert report["dataset_query_count"] == 13
    assert report["system_a_metrics"]["query_count"] == 13
    assert report["system_b_metrics"]["query_count"] == 13
    assert report["system_a_metrics"]["latency_ms"]["p50_total_ms"] == "N/A (mock mode)"
    assert report["mock_harness_runtime_ms"] is not None
    assert "timestamp" in report
    assert "dataset_version" in report

    mock_json = tmp_path / "results.mock.json"
    mock_md = tmp_path / "results.mock.md"
    assert mock_json.is_file()
    assert mock_md.is_file()
    assert json.loads(mock_json.read_text(encoding="utf-8"))["execution_mode"] == "mock"
    assert "## 6. Comparative Results Table" in mock_md.read_text(encoding="utf-8")
    assert live_sentinel.read_text(encoding="utf-8") == '{"sentinel": true}'
