"""Unit tests for the offline ablation benchmark harness (Module 2, 3, 4)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from eval.metrics import aggregate_system_metrics, evaluate_posthoc_guardrail_compliance
from eval.run_ablation import CheckpointCompatibilityError, run_ablation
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


def test_live_pacing_fallback_reporting_and_incremental_recovery(tmp_path: Path, monkeypatch) -> None:
    ds = tmp_path / "mini_eval.jsonl"
    ds.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "query_id": "T01",
                        "query": "Bail under IPC Section 420",
                        "category": "single_angle_answerable",
                        "answerability": "answerable",
                        "expected_abstention": False,
                        "description": "t1",
                    }
                ),
                json.dumps(
                    {
                        "query_id": "T02",
                        "query": "Bail in narcotics cases",
                        "category": "single_angle_answerable",
                        "answerability": "answerable",
                        "expected_abstention": False,
                        "description": "t2",
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    sleeps: list[float] = []
    monkeypatch.setattr("eval.run_ablation.time.sleep", lambda s: sleeps.append(s))

    def _fake_live_retrieve(query: str, filters=None, k: int = 6):
        return {
            "status": "ok",
            "query": query,
            "active_filters": {},
            "count": 2,
            "results": [
                {
                    "chunk_id": "chk_1",
                    "case_id": "c1",
                    "case_title": "A vs State",
                    "court": "Delhi High Court",
                    "region": "Delhi",
                    "date": "2023-05-10",
                    "crime_type": "Cheating",
                    "bail_type": "Regular",
                    "bail_outcome": "Rejected",
                    "bail_cancellation_case": False,
                    "ipc_sections": "420",
                    "bns_mapped_sections": "Unknown",
                    "bnss_mapped_sections": "Unknown",
                    "special_laws": "Unknown",
                    "prior_cases": "Unknown",
                    "chunk_text": "Narcotics and cheating bail under IPC 420.",
                    "rrf_score": 0.032,
                },
                {
                    "chunk_id": "chk_2",
                    "case_id": "c2",
                    "case_title": "B vs State",
                    "court": "Supreme Court of India",
                    "region": "Delhi",
                    "date": "2024-01-10",
                    "crime_type": "Narcotics",
                    "bail_type": "Regular",
                    "bail_outcome": "Rejected",
                    "bail_cancellation_case": False,
                    "ipc_sections": "420",
                    "bns_mapped_sections": "Unknown",
                    "bnss_mapped_sections": "Unknown",
                    "special_laws": "Unknown",
                    "prior_cases": "Unknown",
                    "chunk_text": "Bail rejected due to tampering.",
                    "rrf_score": 0.028,
                },
            ],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    synth_calls: list[str] = []

    def _rate_limited_synth(query: str, retrieval):
        synth_calls.append(query)
        return {
            "status": "fallback",
            "thematic_summary": None,
            "cited_cases": [],
            "statutory_notice": None,
            "fallback_reason": "Gemini synthesis unavailable (429 RateLimit).",
        }

    monkeypatch.setattr("eval.run_ablation.retrieve_judgments", _fake_live_retrieve)
    monkeypatch.setattr("eval.run_ablation.synthesize_reasoning", _rate_limited_synth)

    # First run: test live pacing and fallback counting
    report1 = run_ablation(
        mode="live",
        output_dir=tmp_path,
        dataset_path=ds,
        live_delay_seconds=1.25,
    )
    assert len(sleeps) == 3  # between A&B for T01, between T01&T02, between A&B for T02
    assert all(s == 1.25 for s in sleeps)
    assert report1["completion_status"] == "completed"
    assert report1["completed_queries"] == 2
    assert report1["system_a_metrics"]["fallback_count"] == 2
    assert report1["system_a_metrics"]["api_error_count"] == 2
    assert report1["system_b_metrics"]["fallback_count"] == 2

    # Simulate interrupted run where metadata + T01 were checkpointed; resume must run only T02
    ckpt_path = tmp_path / "results.live.checkpoint.jsonl"
    ckpt_lines = ckpt_path.read_text(encoding="utf-8").splitlines()
    ckpt_path.write_text("\n".join(ckpt_lines[:2]) + "\n", encoding="utf-8")
    synth_calls.clear()

    report2 = run_ablation(
        mode="live",
        output_dir=tmp_path,
        dataset_path=ds,
        live_delay_seconds=0.0,
        resume=True,
    )
    assert report2["completed_queries"] == 2
    assert len(synth_calls) == 2  # T02 System A + T02 System B only (T01 skipped)
    a1 = {k: v for k, v in report1["system_a_metrics"].items() if k != "latency_ms"}
    a2 = {k: v for k, v in report2["system_a_metrics"].items() if k != "latency_ms"}
    b1 = {k: v for k, v in report1["system_b_metrics"].items() if k != "latency_ms"}
    b2 = {k: v for k, v in report2["system_b_metrics"].items() if k != "latency_ms"}
    assert a1 == a2
    assert b1 == b2


def _write_two_query_dataset(path: Path) -> None:
    path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "query_id": "T01",
                        "query": "Bail under IPC Section 420",
                        "category": "single_angle_answerable",
                        "answerability": "answerable",
                        "expected_abstention": False,
                        "description": "t1",
                    }
                ),
                json.dumps(
                    {
                        "query_id": "T02",
                        "query": "What is the best recipe for sourdough bread?",
                        "category": "out_of_scope",
                        "answerability": "unanswerable",
                        "expected_abstention": True,
                        "description": "t2",
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )


def test_checkpoint_metadata_rejects_mismatches_and_missing_header(tmp_path: Path, monkeypatch) -> None:
    ds = tmp_path / "ds.jsonl"
    _write_two_query_dataset(ds)

    run_ablation(mode="mock", output_dir=tmp_path, dataset_path=ds)
    ckpt_path = tmp_path / "results.mock.checkpoint.jsonl"
    lines = ckpt_path.read_text(encoding="utf-8").splitlines()

    # 1. Different dataset fingerprint rejects resume
    ds2 = tmp_path / "ds2.jsonl"
    ds2.write_text(ds.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    # Modify query text while keeping same count so fingerprint differs
    ds2_rows = [json.loads(l) for l in ds.read_text(encoding="utf-8").splitlines() if l.strip()]
    ds2_rows[0]["query"] = "Modified query text"
    ds2.write_text("\n".join(json.dumps(r) for r in ds2_rows) + "\n", encoding="utf-8")
    with pytest.raises(CheckpointCompatibilityError, match="dataset_fingerprint"):
        run_ablation(mode="mock", output_dir=tmp_path, dataset_path=ds2, resume=True)

    # 2. Different Gemini model rejects resume in live mode
    monkeypatch.setenv("GEMINI_MODEL_ID", "gemini-other-model")
    live_ckpt = tmp_path / "results.live.checkpoint.jsonl"
    meta = json.loads(lines[0])
    meta["mode"] = "live"
    meta["model_id"] = "gemini-3.5-flash-lite"
    live_ckpt.write_text(json.dumps(meta) + "\n" + lines[1] + "\n", encoding="utf-8")
    with pytest.raises(CheckpointCompatibilityError, match="model_id"):
        run_ablation(mode="live", output_dir=tmp_path, dataset_path=ds, resume=True)

    # 3. Different benchmark mode in metadata rejects resume
    bad_mode_meta = json.loads(lines[0])
    bad_mode_meta["mode"] = "live"
    ckpt_path.write_text(json.dumps(bad_mode_meta) + "\n" + lines[1] + "\n", encoding="utf-8")
    with pytest.raises(CheckpointCompatibilityError, match="mode"):
        run_ablation(mode="mock", output_dir=tmp_path, dataset_path=ds, resume=True)

    # 4. Missing metadata header rejects resume safely
    ckpt_path.write_text(lines[1] + "\n", encoding="utf-8")
    with pytest.raises(CheckpointCompatibilityError, match="no metadata header"):
        run_ablation(mode="mock", output_dir=tmp_path, dataset_path=ds, resume=True)


def test_checkpoint_recovery_handles_truncated_malformed_and_duplicates(tmp_path: Path) -> None:
    ds = tmp_path / "ds.jsonl"
    _write_two_query_dataset(ds)

    baseline = run_ablation(mode="mock", output_dir=tmp_path, dataset_path=ds)
    ckpt_path = tmp_path / "results.mock.checkpoint.jsonl"
    lines = ckpt_path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3  # metadata + T01 + T02

    # Build corrupted checkpoint:
    # - metadata (line 0)
    # - valid T01 (line 1)
    # - malformed intermediate line
    # - duplicate T01 with altered guardrail_passed (must NOT overwrite original T01!)
    # - truncated final line (T02 cut off mid-JSON)
    dup_t01 = json.loads(lines[1])
    dup_t01["sys_b"]["guardrail_passed"] = False
    corrupted_text = "\n".join(
        [
            lines[0],
            lines[1],
            "{broken intermediate json",
            json.dumps(dup_t01),
            '{"record_type": "query_result", "query_id": "T02", "sys_a":',
        ]
    )
    ckpt_path.write_text(corrupted_text, encoding="utf-8")

    resumed = run_ablation(mode="mock", output_dir=tmp_path, dataset_path=ds, resume=True)
    assert resumed["checkpoint_recovery"]["malformed_found"] is True
    warnings = resumed["checkpoint_recovery"]["warnings"]
    assert any(w.startswith("malformed_intermediate_line:") for w in warnings)
    assert any(w.startswith("duplicate_query_id:T01:") for w in warnings)
    assert any(w.startswith("truncated_final_line:") for w in warnings)

    # Original corrupted checkpoint preserved as .jsonl.bak
    bak_path = ckpt_path.with_suffix(".jsonl.bak")
    assert bak_path.is_file()
    assert bak_path.read_text(encoding="utf-8") == corrupted_text

    # Resumed results must match uninterrupted baseline (duplicate T01 did not overwrite)
    assert resumed["completed_queries"] == 2
    assert resumed["system_a_metrics"] == baseline["system_a_metrics"]
    assert resumed["system_b_metrics"] == baseline["system_b_metrics"]
