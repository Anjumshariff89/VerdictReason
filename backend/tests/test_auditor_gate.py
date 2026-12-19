"""Comprehensive unit tests for the synchronous post-generation auditor_gate."""

from __future__ import annotations

import json
from typing import Any

from src.auditor_gate import audit, split_legal_sentences
from src.constants import RESEARCH_AID_NOTICE, TRANSITION_NOTICE
from src.schemas import AnalyzeResponse
from src.statutory_resolver.schemas import StatutoryResolverResult


def _make_case(case_id: str = "case_001", title: str = "A vs State of Maharashtra") -> dict[str, Any]:
    return {
        "case_id": case_id,
        "case_title": title,
        "court": "Supreme Court of India",
        "region": "Maharashtra",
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
        "chunk_text": "Bail was rejected due to tampering risk.",
        "rrf_score": 0.9,
    }


def _resolver_with_transition() -> StatutoryResolverResult:
    return StatutoryResolverResult(
        detected_sections=["IPC 420"],
        normalized_ids=["IPC_420"],
        transition_notice=TRANSITION_NOTICE,
        status="ok",
        data_version="0.0.0-unpopulated",
    )


def _resolver_without_transition() -> StatutoryResolverResult:
    return StatutoryResolverResult(
        transition_notice=None,
        status="no_match",
        data_version="0.0.0-unpopulated",
    )


def test_legal_sentence_splitter_preserves_abbreviations() -> None:
    text = (
        "In Crl.A. No. 123 of 2023, Hon'ble Dr. Justice Rao v. State of U.P. Ors. "
        "considered Sec. 438 Cr.P.C. and s. 420 I.P.C. Bail was denied."
    )
    sentences = split_legal_sentences(text)
    assert len(sentences) == 2
    assert sentences[0].startswith("In Crl.A. No. 123")
    assert sentences[1] == "Bail was denied."


def test_hallucinated_case_id_and_empty_group_removed() -> None:
    payload = {
        "status": "ok",
        "query": "bail in cheating",
        "thematic_summary": (
            "Based on the cases retrieved, the following patterns appear.\n"
            "### Theme 1: Hallucinated Only\n"
            "* Reference to case_999 was made.\n"
            "### Theme 2: Grounded\n"
            "* Tampering risk was noted [A vs State of Maharashtra, Supreme Court of India, 2023-05-10]."
        ),
        "cited_cases": ["A vs State of Maharashtra", "Fake Case", "case_999"],
        "retrieved_cases": [_make_case("case_001"), _make_case("case_999", "Fake Case")],
    }
    resp, log = audit(json.dumps(payload), {"case_001"}, _resolver_without_transition())
    assert resp.status == "ok"
    assert [c.case_id for c in resp.retrieved_cases] == ["case_001"]
    assert resp.cited_cases == ["A vs State of Maharashtra"]
    assert "case_999" in log.dropped_case_ids
    assert "Fake Case" in log.dropped_case_ids
    assert "case_999" not in resp.model_dump_json()
    assert len(log.removed_groups) == 1
    assert log.removed_groups[0].label == "### Theme 1: Hallucinated Only"


def test_free_text_ungrounded_citation_stripped_and_deduplicated() -> None:
    payload = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": (
            "Based on the cases retrieved, patterns appear.\n"
            "### Theme 1: Reasoning\n"
            "* In [Ghost Case vs State, High Court, 2022-01-01], bail was refused. "
            "In [A vs State of Maharashtra, Supreme Court of India, 2023-05-10], tampering mattered."
        ),
        "cited_cases": ["A vs State of Maharashtra"],
        "retrieved_cases": [_make_case("case_001")],
    }
    resp, log = audit(payload, {"case_001"}, _resolver_without_transition())
    assert "Ghost Case" not in (resp.thematic_summary or "")
    assert "A vs State of Maharashtra" in (resp.thematic_summary or "")
    assert len(log.stripped_sentences) == 1
    assert log.stripped_sentences[0].reason_code == "UNGROUNDED_CASE_REFERENCE"


def test_malformed_json_and_schema_errors_fail_closed() -> None:
    for bad in ("{not valid json", {"status": "ok"}, 12345):
        resp, log = audit(bad, {"case_001"}, _resolver_with_transition())
        assert isinstance(resp, AnalyzeResponse)
        assert resp.status == "fallback"
        assert resp.disclaimer == RESEARCH_AID_NOTICE
        assert resp.statutory_notice == TRANSITION_NOTICE
        assert log.fallback_used is True
        assert log.fallback_reason == "SCHEMA_VALIDATION_FAILED"
        AnalyzeResponse.model_validate(resp.model_dump())


def test_mandatory_notices_enforced_by_replacement() -> None:
    payload = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": "Based on the cases retrieved, tampering risk mattered.",
        "disclaimer": "LLM invented advice disclaimer.",
        "statutory_notice": "LLM invented statutory notice.",
        "retrieved_cases": [_make_case("case_001")],
    }
    resp_no_trans, log_no_trans = audit(payload, {"case_001"}, _resolver_without_transition())
    assert resp_no_trans.disclaimer == RESEARCH_AID_NOTICE
    assert resp_no_trans.statutory_notice is None
    assert log_no_trans.notices_enforced.llm_disclaimer_replaced is True
    assert log_no_trans.notices_enforced.llm_statutory_notice_replaced is True

    resp_with_trans, _ = audit(payload, {"case_001"}, _resolver_with_transition())
    assert resp_with_trans.statutory_notice == TRANSITION_NOTICE


def test_framing_injected_and_not_duplicated() -> None:
    no_frame = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": "Tampering risk was cited by the court.",
        "retrieved_cases": [_make_case("case_001")],
    }
    resp1, log1 = audit(no_frame, {"case_001"}, _resolver_without_transition())
    assert (resp1.thematic_summary or "").startswith("Based on the cases retrieved,")
    assert log1.framing_injected is True

    has_frame = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": "Based on the cases retrieved, tampering risk was cited.",
        "retrieved_cases": [_make_case("case_001")],
    }
    resp2, log2 = audit(has_frame, {"case_001"}, _resolver_without_transition())
    assert resp2.thematic_summary == "Based on the cases retrieved, tampering risk was cited."
    assert log2.framing_injected is False


def test_disallowed_stripping_and_safe_preservation() -> None:
    payload = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": (
            "Based on the cases retrieved, key findings follow.\n"
            "### Theme 1: Mixed\n"
            "* A two-judge bench noted Section 438 CrPC and one-third of the sentence in 2 of the 5 retrieved cases. "
            "In 78% of cases courts reject bail. "
            "This approach is common. "
            "Bail is always granted when parity exists. "
            "Justice Sharma tends to be lenient in such matters."
        ),
        "retrieved_cases": [_make_case("case_001")],
    }
    resp, log = audit(payload, {"case_001"}, _resolver_with_transition())
    summary = resp.thematic_summary or ""
    assert "two-judge bench" in summary
    assert "Section 438 CrPC" in summary
    assert "one-third of the sentence" in summary
    assert "2 of the 5 retrieved cases" in summary
    assert "78%" not in summary
    assert "This approach is common" not in summary
    assert "always granted" not in summary
    assert "tends to be lenient" not in summary

    reasons = [s.reason_code for s in log.stripped_sentences]
    assert "UNSUPPORTED_STATISTIC" in reasons
    assert "DANGLING_REFERENCE" in reasons
    assert "ABSOLUTE_RULE" in reasons
    assert "JUDGE_BIAS" in reasons


def test_audit_log_contains_no_raw_sentences_or_query(monkeypatch: Any) -> None:
    monkeypatch.setenv("AUDIT_HMAC_SECRET", "test-secret-key")
    secret_phrase = "SUPER_SECRET_SENTENCE_TEXT_987"
    secret_query = "USER_QUERY_SECRET_123"
    payload = {
        "status": "ok",
        "query": secret_query,
        "thematic_summary": f"Based on the cases retrieved, {secret_phrase} has a 90% win rate.",
        "retrieved_cases": [_make_case("case_001")],
    }
    _, log = audit(payload, {"case_001"}, _resolver_without_transition())
    serialized_log = log.model_dump_json()
    assert secret_phrase not in serialized_log
    assert secret_query not in serialized_log
    assert log.stripped_sentences[0].sentence_hmac is not None


def test_auditor_internal_exception_returns_safe_fallback(monkeypatch: Any) -> None:
    def _boom(*args: Any, **kwargs: Any) -> Any:
        raise RuntimeError("boom")

    monkeypatch.setattr("src.auditor_gate.gate.split_legal_sentences", _boom)
    payload = {
        "status": "ok",
        "query": "bail",
        "thematic_summary": "Based on the cases retrieved, valid text.",
        "retrieved_cases": [_make_case("case_001")],
    }
    resp, log = audit(payload, {"case_001"}, _resolver_with_transition())
    assert resp.status == "fallback"
    assert resp.disclaimer == RESEARCH_AID_NOTICE
    assert resp.statutory_notice == TRANSITION_NOTICE
    assert log.fallback_used is True
    assert log.fallback_reason == "AUDITOR_INTERNAL_ERROR"
