"""Phase 3B tests: BSA/IEA evidence intelligence, query planning, critic, and eval dataset."""

from __future__ import annotations

import json
from pathlib import Path

from src.auditor_gate import audit
from src.evidence_classifier import classify_evidence_query
from src.evidence_critic import evaluate_coverage, reformulate_query
from src.guardrails import validate_query
from src.query_planner import MAX_INITIAL_SUBQUERIES, execute_query_plan, plan_queries
from src.statutory_resolver import DEFAULT_MAPPING_PATH, StatutoryResolver


def test_evidence_classifier_bsa_iea_and_non_evidence_separation() -> None:
    bsa_q = classify_evidence_query("Admissibility of electronic records under BSA")
    assert bsa_q.is_evidence_query is True
    assert "BSA" in bsa_q.statutory_acts
    assert bsa_q.has_electronic_evidence is True
    assert "electronic_evidence" in bsa_q.evidence_topics
    assert "admissibility_authentication" in bsa_q.evidence_topics

    iea_q = classify_evidence_query("Section 65B Indian Evidence Act certificate")
    assert iea_q.is_evidence_query is True
    assert "IEA" in iea_q.statutory_acts
    assert iea_q.has_historical_iea is True

    # Non-evidence bail query must NOT be misclassified as an evidence query
    bail_q = classify_evidence_query("What factors do courts consider when granting regular bail in cheating cases?")
    assert bail_q.is_evidence_query is False
    assert bail_q.evidence_topics == []

    # Guardrails allow BSA/IEA evidence queries but still block off-topic queries
    assert validate_query("Admissibility of electronic records under Bharatiya Sakshya Adhiniyam")["allowed"] is True
    assert validate_query("Best recipe for sourdough bread")["allowed"] is False


def test_evidence_query_planner_preserves_iea_bsa_and_caps_subqueries() -> None:
    resolver = StatutoryResolver(mapping_path=DEFAULT_MAPPING_PATH)
    q = "Compare electronic evidence certification, expert opinion, and burden of proof under Section 65B IEA and BSA."
    res = resolver.resolve(query_text=q)
    plan = plan_queries(q, statutory_resolver_result=res)

    assert plan.is_multi_angle is True
    assert plan.plan_reason == "evidence_multi_issue"
    assert 2 <= len(plan.subqueries) <= MAX_INITIAL_SUBQUERIES
    assert plan.raw_query == q
    assert "IEA_65B" in res.historical_ids
    assert "IEA_65B" in res.unverified_ids


def test_evidence_retrieval_provenance_and_dedup() -> None:
    q = "Compare documentary evidence and oral evidence in bail orders"
    plan = plan_queries(q)

    def _mock_retrieve(query: str, filters=None, k: int = 6):
        return {
            "status": "ok",
            "query": query,
            "active_filters": filters or {},
            "count": 2,
            "results": [
                {
                    "chunk_id": "case_ev_1__chunk_0",
                    "case_id": "case_ev_1",
                    "case_title": "Ramesh vs State",
                    "court": "Delhi High Court",
                    "date": "2023-05-10",
                    "ipc_sections": "420",
                    "chunk_text": "Documentary evidence and certified copy examined under Indian Evidence Act.",
                    "rrf_score": 0.031,
                },
                {
                    "chunk_id": "case_ev_1__chunk_1",
                    "case_id": "case_ev_1",
                    "case_title": "Ramesh vs State",
                    "court": "Delhi High Court",
                    "date": "2023-05-10",
                    "ipc_sections": "420",
                    "chunk_text": "Oral evidence of investigating officer weighed alongside documents.",
                    "rrf_score": 0.025,
                },
            ],
        }

    merged = execute_query_plan(plan, retrieve_fn=_mock_retrieve, k=6)
    assert len(merged.passages) == 2
    assert {p["chunk_id"] for p in merged.passages} == {"case_ev_1__chunk_0", "case_ev_1__chunk_1"}


def test_evidence_critic_rejects_generic_only_passages_and_reformulates() -> None:
    q = "How do courts evaluate electronic evidence certification?"
    generic_passages = [
        {
            "case_id": "c1",
            "case_title": "State vs A",
            "chunk_text": "The court considered general evidence in this bail application.",
            "rrf_score": 0.012,
        }
    ]
    low_cov = evaluate_coverage(q, generic_passages)
    assert low_cov.coverage_status == "insufficient"
    assert low_cov.reason == "missing_evidence_topic_support"

    medium_generic = [
        {
            "case_id": "c1",
            "case_title": "State vs A",
            "chunk_text": "The court considered general evidence in this bail application.",
            "rrf_score": 0.025,
        }
    ]
    weak_cov = evaluate_coverage(q, medium_generic)
    assert weak_cov.coverage_status == "weak"
    assert weak_cov.reason == "weak_evidence_topic_coverage"

    reformulated = reformulate_query(q)
    assert "electronic" in reformulated.lower()

    adequate_passages = [
        {
            "case_id": "c1",
            "case_title": "State vs A",
            "chunk_text": "Electronic records and digital evidence require authentication certificate.",
            "rrf_score": 0.028,
        },
        {
            "case_id": "c2",
            "case_title": "State vs B",
            "chunk_text": "Electronic-record certificate under Section 65B IEA discussed.",
            "rrf_score": 0.024,
        },
    ]
    ok_cov = evaluate_coverage(q, adequate_passages)
    assert ok_cov.coverage_status == "sufficient"


def test_auditor_preserves_iea_citation_and_blocks_fabricated_case() -> None:
    payload = {
        "status": "ok",
        "query": "Section 65B IEA electronic evidence",
        "thematic_summary": (
            "Based on the cases retrieved, electronic records under Section 65B IEA were "
            "examined in [Ramesh vs State, Delhi High Court, 2023-05-10]. "
            "Fabricated rulings in [Fake vs State, Supreme Court, 2025-01-01] are not real."
        ),
        "cited_cases": ["Ramesh vs State", "Fake vs State"],
        "retrieved_cases": [
            {
                "case_id": "case_ev_1",
                "case_title": "Ramesh vs State",
                "court": "Delhi High Court",
                "date": "2023-05-10",
                "chunk_text": "Section 65B IEA electronic records.",
                "rrf_score": 0.03,
            }
        ],
    }
    audited, log = audit(payload, {"case_ev_1"}, None)
    assert audited.cited_cases == ["Ramesh vs State"]
    assert "Fake vs State" in log.dropped_case_ids
    assert "Section 65B IEA" in (audited.thematic_summary or "")


def test_bsa_eval_dataset_exists_and_has_14_valid_categories() -> None:
    eval_path = Path(__file__).resolve().parents[1] / "eval" / "eval_bsa_queries.v1.jsonl"
    rows = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 14
    assert len({r["query_id"] for r in rows}) == 14
    assert any(r["expected_abstention"] is True for r in rows)
    assert any(r["category"] == "historical_iea_reference" for r in rows)
