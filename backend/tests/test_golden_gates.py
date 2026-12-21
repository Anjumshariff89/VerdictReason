"""Golden regression gates for statutory verification, discrepancy filtering, and citation integrity."""

from __future__ import annotations

from src.evidence_critic.critic import filter_verified_statutory_results, is_passage_verified
from src.schemas import RetrievedCase
from src.statutory_resolver.schemas import StatutoryResolverResult
import app as backend_app


def test_a_strict_reviewer_signoff_validation() -> None:
    """Test A: reviewer_sign_off must strictly be Boolean True; unresolved discrepancies still block."""
    for bad_sign_off in ("true", 1, 0, None, False):
        assert (
            is_passage_verified(
                {
                    "document_type": "bsa_statutory_text",
                    "verification_status": "human_verified",
                    "reviewer_sign_off": bad_sign_off,
                }
            )
            is False
        )

    # Missing reviewer_sign_off also rejected
    assert (
        is_passage_verified(
            {
                "document_type": "bsa_statutory_text",
                "verification_status": "human_verified",
            }
        )
        is False
    )

    # Explicit Boolean True does NOT bypass unresolved discrepancies
    assert (
        is_passage_verified(
            {
                "document_type": "bsa_statutory_text",
                "verification_status": "human_verified",
                "reviewer_sign_off": True,
                "discrepancy_id": "BSA-DISC-001",
                "resolved": False,
            }
        )
        is False
    )
    assert (
        is_passage_verified(
            {
                "document_type": "bsa_statutory_text",
                "verification_status": "human_verified",
                "reviewer_sign_off": True,
                "unresolved_discrepancies": ["BSA-DISC-001"],
            }
        )
        is False
    )

    # Explicit Boolean True with human_verified and no discrepancies passes
    assert (
        is_passage_verified(
            {
                "document_type": "bsa_statutory_text",
                "verification_status": "human_verified",
                "reviewer_sign_off": True,
            }
        )
        is True
    )


def test_b_discrepancy_filtering_preserves_judicial_and_verified_statutory() -> None:
    """Test B: BSA-DISC-001 & unverified statutory dropped; judicial & verified statutory preserved."""
    disc_001_chunk = {
        "case_id": "BSA_143",
        "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",
        "document_type": "bsa_statutory_text",
        "verification_status": "human_verified",
        "reviewer_sign_off": True,
        "discrepancy_id": "BSA-DISC-001",
        "resolved": False,
        "chunk_text": "Order of examinations.",
    }
    unverified_stat = {
        "case_id": "BSA_63",
        "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_63__part_0",
        "document_type": "bsa_statutory_text",
        "verification_status": "pending_review",
        "chunk_text": "Admissibility of electronic records.",
    }
    verified_stat = {
        "case_id": "BSA_2",
        "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_2__part_0",
        "document_type": "bsa_statutory_text",
        "verification_status": "human_verified",
        "reviewer_sign_off": True,
        "chunk_text": "Definitions.",
    }
    judicial = {
        "case_id": "CASE_2024_01",
        "chunk_id": "CASE_2024_01__chunk_0",
        "document_type": "judicial_decision",
        "case_title": "State v. Kumar",
        "chunk_text": "Bail granted on parity.",
    }

    filtered = filter_verified_statutory_results(
        [disc_001_chunk, unverified_stat, verified_stat, judicial]
    )
    assert [p["case_id"] for p in filtered] == ["BSA_2", "CASE_2024_01"]


def test_c_citation_integrity_strips_fabricated_and_records_safe_trace() -> None:
    """Test C: finalize_response strips fabricated case_id/chunk_id and records safe AgentTrace status."""
    legit_case = RetrievedCase(
        case_id="CASE_LEGIT_001",
        case_title="State v. Sharma",
        court="Delhi High Court",
        date="2024-03-10",
        chunk_text="Bail granted considering clean antecedents.",
    )
    fabricated_case = RetrievedCase(
        case_id="CASE-999",
        case_title="Fake Case",
        court="Unknown",
        date="2024-01-01",
        chunk_text="Fabricated content.",
    )

    raw_payload = {
        "status": "ok",
        "query": "bail on parity",
        "thematic_summary": (
            "Based on the cases retrieved:\n"
            "### Parity\n"
            "Courts granted bail considering clean antecedents [CASE_LEGIT_001].\n"
            "Another ruling [CASE-999] [case_fabricated_888] claimed automatic bail.\n"
        ),
        "cited_cases": ["CASE_LEGIT_001", "CASE-999", "case_fabricated_888"],
        "retrieved_cases": [legit_case.model_dump(), fabricated_case.model_dump()],
    }

    resp = backend_app.finalize_response(
        raw_payload,
        query="bail on parity",
        retrieved_case_ids={"CASE_LEGIT_001"},
        resolver_result=StatutoryResolverResult(transition_notice=None, status="no_match", data_version="v1"),
    )

    # Legitimate citation preserved; fabricated case_id and chunk_id stripped
    assert resp.cited_cases == ["CASE_LEGIT_001"]
    assert [c.case_id for c in resp.retrieved_cases] == ["CASE_LEGIT_001"]
    assert "CASE-999" not in (resp.thematic_summary or "")
    assert "case_fabricated_888" not in (resp.thematic_summary or "")

    # Recorded in existing AgentTrace schema field without sensitive content
    assert resp.agent_trace is not None
    assert resp.agent_trace.guardrail_status == "redacted"
    assert resp.agent_trace.verified_citation_count == 1
    assert resp.guardrail_audit is not None
    assert len(resp.guardrail_audit["removed_citations"]) >= 2

    # Edge case: missing/malformed citation identifiers fail closed without crash
    malformed = backend_app.finalize_response(
        {"status": "ok", "query": "bail", "cited_cases": ["", "UNKNOWN_ID"], "retrieved_cases": []},
        query="bail",
        retrieved_case_ids={"CASE_LEGIT_001"},
        resolver_result=StatutoryResolverResult(transition_notice=None, status="no_match", data_version="v1"),
    )
    assert malformed.cited_cases == []
    assert malformed.agent_trace is not None
    assert malformed.agent_trace.guardrail_status == "redacted"
