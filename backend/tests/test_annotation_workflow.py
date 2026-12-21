"""Tests for the VerdictReason human annotation workflow and eval_queries.v2.jsonl."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from eval.annotation_workflow import (
    AnnotationRecord,
    apply_annotation_update,
    load_annotation_dataset,
    save_annotation_dataset_atomic,
    verify_annotation_audit_trail,
)

V2_DATASET_PATH = Path(__file__).resolve().parents[1] / "eval" / "eval_queries.v2.jsonl"


def test_v2_dataset_loads_cleanly_and_remains_pending_human_annotation() -> None:
    records = load_annotation_dataset(V2_DATASET_PATH)
    assert len(records) == 10
    for rec in records:
        assert rec.annotation_status == "PENDING_HUMAN_ANNOTATION"
        assert rec.reviewer_decision == "pending"
        assert rec.expected_case_ids == []
        assert rec.expected_citations == []


def test_incomplete_or_placeholder_annotation_cannot_be_approved() -> None:
    base = AnnotationRecord(
        query_id="V2-Q01",
        query="What reasons do courts give when rejecting bail in narcotics cases?",
        query_intent="pure_judicial",
        expected_abstention=False,
        statutory_verification_required=False,
    )

    # Missing reviewer qualification / placeholder reviewer
    with pytest.raises((ValidationError, ValueError)):
        apply_annotation_update(
            base,
            expected_case_ids=["CASE_1"],
            expected_citations=["State v. X"],
            reviewer_decision="approved",
            reviewer_id="todo",
            reviewer_name="Adv. A",
            reviewer_qualification="LLB",
            evidence_references=["judgment_pdf_p1"],
            source_references=["bail_judgment_chunks:CASE_1"],
            review_date="2026-12-20",
            annotation_status="APPROVED",
        )

    # Missing expected_case_ids / expected_citations on non-abstention judicial query
    with pytest.raises(ValidationError):
        apply_annotation_update(
            base,
            expected_case_ids=[],
            expected_citations=[],
            reviewer_decision="approved",
            reviewer_id="REV-001",
            reviewer_name="Adv. A",
            reviewer_qualification="Advocate, High Court",
            evidence_references=["judgment_pdf_p1"],
            source_references=["bail_judgment_chunks:CASE_1"],
            review_date="2026-12-20",
            annotation_status="APPROVED",
        )

    # Open disagreement blocks APPROVED
    with pytest.raises(ValidationError):
        apply_annotation_update(
            base,
            expected_case_ids=["CASE_1"],
            expected_citations=["State v. X"],
            reviewer_decision="approved",
            reviewer_id="REV-001",
            reviewer_name="Adv. A",
            reviewer_qualification="Advocate, High Court",
            evidence_references=["judgment_pdf_p1"],
            source_references=["bail_judgment_chunks:CASE_1"],
            review_date="2026-12-20",
            disagreement_status="open",
            adjudication_status="pending_adjudication",
            annotation_status="APPROVED",
        )

    # Future review_date rejected
    with pytest.raises(ValidationError):
        apply_annotation_update(
            base,
            expected_case_ids=["CASE_1"],
            expected_citations=["State v. X"],
            reviewer_decision="approved",
            reviewer_id="REV-001",
            reviewer_name="Adv. A",
            reviewer_qualification="Advocate, High Court",
            evidence_references=["judgment_pdf_p1"],
            source_references=["bail_judgment_chunks:CASE_1"],
            review_date="2099-01-01",
            annotation_status="APPROVED",
        )


def test_valid_annotation_update_preserves_query_and_verifies_audit_chain(tmp_path: Path) -> None:
    base = AnnotationRecord(
        query_id="V2-Q01",
        query="What reasons do courts give when rejecting bail in narcotics cases?",
        query_intent="pure_judicial",
        expected_abstention=False,
        statutory_verification_required=False,
    )
    updated = apply_annotation_update(
        base,
        expected_case_ids=["CASE_101"],
        expected_citations=["State v. Example, Delhi High Court, 2024-02-01"],
        reviewer_decision="approved",
        reviewer_id="REV-101",
        reviewer_name="Qualified Reviewer",
        reviewer_qualification="Advocate (Bar Council Reg.)",
        evidence_references=["verified_judgment_excerpt_p3"],
        source_references=["bail_judgment_chunks:CASE_101"],
        review_date="2026-12-20",
        annotation_status="APPROVED",
        details="Verified against indexed judgment",
    )
    assert updated.query == base.query
    assert updated.annotation_status == "APPROVED"
    assert len(updated.audit_trail) == 1
    assert verify_annotation_audit_trail(updated) is True

    out_path = tmp_path / "annotated.jsonl"
    save_annotation_dataset_atomic([updated], out_path)
    reloaded = load_annotation_dataset(out_path)
    assert len(reloaded) == 1
    assert verify_annotation_audit_trail(reloaded[0]) is True


def test_eval_readiness_metrics_p99_retrieval_recall_and_completeness() -> None:
    from eval.metrics import (
        compute_dataset_completeness,
        compute_latency_percentiles,
        compute_retrieval_recall,
        compute_statutory_rejection_stats,
    )

    v2_records = [r.model_dump() for r in load_annotation_dataset(V2_DATASET_PATH)]
    comp = compute_dataset_completeness(v2_records)
    assert comp["total_queries"] == 10
    assert comp["pending_human_annotation"] == 10
    assert comp["approved_count"] == 0
    assert comp["completeness_pct"] == 0.0

    rec_sample = [
        {
            "expected_case_ids": ["c1", "c2"],
            "retrieved_case_ids": ["c1", "c3"],
            "rejected_unverified_statutory_count": 2,
            "retrieval_latency_ms": 100.0,
            "generation_latency_ms": 200.0,
            "total_latency_ms": 310.0,
        }
    ]
    assert compute_retrieval_recall(rec_sample)["retrieval_recall_pct"] == 50.0
    assert compute_statutory_rejection_stats(rec_sample)["rejected_unverified_statutory_total"] == 2
    lat = compute_latency_percentiles(rec_sample, mode="live")
    assert lat["e2e_p99_ms"] == 310.0
    assert lat["retrieval_p99_ms"] == 100.0
    assert lat["generation_p99_ms"] == 200.0
