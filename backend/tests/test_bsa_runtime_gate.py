"""Mandatory negative & API-level fail-closed tests for BSA runtime gate (60-Min Sprint)."""

from __future__ import annotations

import json
from unittest.mock import patch

from fastapi.testclient import TestClient

import app as backend_app
from src.bsa_workspace import (
    DEFAULT_WORKSPACE_PATH,
    get_entry_view,
    load_workspace,
    lookup_verified_bsa_section,
)
from src.evidence_critic.critic import filter_verified_statutory_results, is_passage_verified


def test_all_172_pending_review_entries_and_bsa_disc_001_blocked_by_lookup() -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)
    for sec in ("1", "2", "23", "39", "63", "143", "SCHEDULE_PART_A", "SCHEDULE_PART_B"):
        res = lookup_verified_bsa_section(sec, workspace=ws)
        assert res["verified"] is False
        assert res["status"] == "blocked_unverified"
        assert res["chunks"] == []

    # Missing section & empty input return controlled responses
    missing = lookup_verified_bsa_section("999", workspace=ws)
    assert missing["verified"] is False
    assert missing["status"] == "not_found"

    empty = lookup_verified_bsa_section("   ", workspace=ws)
    assert empty["verified"] is False
    assert empty["status"] == "invalid_input"


def test_invalid_or_tampered_approval_metadata_fails_closed() -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)

    # Tampered human_verified without sign_off fails closed
    tampered = json.loads(json.dumps(ws))
    tampered["entries"][0]["reviewer_decision"]["persisted_enum_status"] = "human_verified"
    tampered["entries"][0]["reviewer_decision"]["sign_off"] = False
    res = lookup_verified_bsa_section("1", workspace=tampered)
    assert res["verified"] is False
    assert res["status"] == "blocked_invalid_metadata"

    # Tampered audit_trail fails closed
    tampered_trail = json.loads(json.dumps(ws))
    tampered_trail["audit_trail"] = [{"seq": 99, "prev_hash": "bad", "event_hash": "bad"}]
    res_trail = lookup_verified_bsa_section("1", workspace=tampered_trail)
    assert res_trail["verified"] is False
    assert res_trail["status"] == "blocked_invalid_metadata"

    # Chunk traceability preserved on offline view
    view = get_entry_view(ws, "143")
    assert view["chunks"][0]["chunk_id"] == "bsa_2023_act47__as_on_2025-10-06__sec_143__part_0"
    assert view["chunks"][0]["page_start"] == 46


def test_passage_gate_rejects_unverified_and_bsa_disc_001_statutory_passages() -> None:
    for bad_status in (
        None,
        "",
        "pending_review",
        "in_review",
        "discrepancy_found",
        "awaiting_legal_confirmation",
        "rejected",
    ):
        assert (
            is_passage_verified(
                {
                    "document_type": "bsa_statutory_text",
                    "verification_status": bad_status,
                }
            )
            is False
        )

    # human_verified with missing, False, None, string "true", or int 1 reviewer_sign_off fails closed
    for doc_type in ("bsa_statutory_text", "historical_iea_statutory_text"):
        assert (
            is_passage_verified(
                {
                    "document_type": doc_type,
                    "verification_status": "human_verified",
                }
            )
            is False
        )
        for bad_sign_off in (False, None, "true", "True", 1, 0):
            assert (
                is_passage_verified(
                    {
                        "document_type": doc_type,
                        "verification_status": "human_verified",
                        "reviewer_sign_off": bad_sign_off,
                    }
                )
                is False
            )

        # Explicit Boolean True passes when no unresolved discrepancies exist
        assert (
            is_passage_verified(
                {
                    "document_type": doc_type,
                    "verification_status": "human_verified",
                    "reviewer_sign_off": True,
                }
            )
            is True
        )

    # Any unresolved discrepancy_id (not only BSA-DISC-001) cannot silently pass
    for disc_id in ("BSA-DISC-001", "BSA-DISC-002", "CUSTOM-DISC-99"):
        assert (
            is_passage_verified(
                {
                    "document_type": "bsa_statutory_text",
                    "verification_status": "human_verified",
                    "reviewer_sign_off": True,
                    "discrepancy_id": disc_id,
                }
            )
            is False
        )
        for bad_resolved in (False, None, "true", 1):
            assert (
                is_passage_verified(
                    {
                        "document_type": "bsa_statutory_text",
                        "verification_status": "human_verified",
                        "reviewer_sign_off": True,
                        "discrepancy_id": disc_id,
                        "resolved": bad_resolved,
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
                "discrepancy_id": "BSA-DISC-002",
                "resolved": True,
                "discrepancy_status": "open",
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
                "discrepancy_id": "BSA-DISC-002",
                "resolved": True,
                "discrepancy_status": "resolved",
            }
        )
        is True
    )

    # Normal non-statutory judicial_decision continues passing
    assert is_passage_verified({"case_id": "CASE-1", "case_title": "Bail Order"}) is True


def test_api_retrieve_and_analyze_drop_unverified_bsa_while_preserving_judicial() -> None:
    client = TestClient(backend_app.app)

    unverified_bsa = {
        "case_id": "BSA_143",
        "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",
        "case_title": "Bharatiya Sakshya Adhiniyam Section 143",
        "court": "India Code",
        "date": "2023-12-25",
        "bail_outcome": "Unknown",
        "bail_type": "Unknown",
        "crime_type": "Unknown",
        "ipc_sections": "Unknown",
        "document_type": "bsa_statutory_text",
        "verification_status": "pending_review",
        "chunk_text": "Order of examinations...",
        "rrf_score": 0.9,
    }
    valid_judicial = {
        "case_id": "JUDICIAL_001",
        "chunk_id": "JUDICIAL_001__chunk_0",
        "case_title": "State v. Accused",
        "court": "Delhi High Court",
        "date": "2024-05-01",
        "bail_outcome": "Granted",
        "bail_type": "Regular",
        "crime_type": "Cheating",
        "ipc_sections": "420",
        "chunk_text": "Bail granted considering custody duration.",
        "rrf_score": 0.8,
    }

    # 1. /api/retrieve drops unverified BSA and returns only non-BSA judicial result
    with patch("app.retrieve_judgments") as mock_ret:
        mock_ret.return_value = {
            "status": "ok",
            "query": "electronic evidence bail",
            "active_filters": {},
            "count": 2,
            "results": [unverified_bsa, valid_judicial],
            "no_match_message": None,
            "suggested_relaxations": [],
        }
        resp = client.post("/api/retrieve", json={"query": "electronic evidence bail", "k": 5})
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] == 1
        assert [r["case_id"] for r in body["results"]] == ["JUDICIAL_001"]

    # 2. /api/retrieve with ONLY unverified BSA returns no_match (fail-closed)
    with patch("app.retrieve_judgments") as mock_ret:
        mock_ret.return_value = {
            "status": "ok",
            "query": "BSA section 143",
            "active_filters": {},
            "count": 1,
            "results": [unverified_bsa],
            "no_match_message": None,
            "suggested_relaxations": [],
        }
        resp = client.post("/api/retrieve", json={"query": "BSA section 143", "k": 5})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "no_match"
        assert body["count"] == 0
        assert body["results"] == []

    # 3. /api/analyze abstains cleanly when only unverified BSA passages are retrieved
    with patch("app.retrieve_judgments") as mock_ret:
        mock_ret.return_value = {
            "status": "ok",
            "query": "Section 63 BSA electronic records",
            "active_filters": {},
            "count": 1,
            "results": [unverified_bsa],
            "no_match_message": None,
            "suggested_relaxations": [],
        }
        resp = client.post("/api/analyze", json={"query": "Section 63 BSA electronic records", "k": 5})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "abstained"
        assert body["retrieved_cases"] == []


def test_api_retrieve_and_analyze_reject_missing_or_non_bool_signoff_and_other_discrepancies() -> None:
    client = TestClient(backend_app.app)

    missing_signoff = {
        "case_id": "BSA_63_UNSIGNED",
        "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_63__part_0",
        "case_title": "Bharatiya Sakshya Adhiniyam Section 63",
        "court": "India Code",
        "date": "2023-12-25",
        "document_type": "bsa_statutory_text",
        "verification_status": "human_verified",
        "chunk_text": "Admissibility of electronic records...",
        "rrf_score": 0.9,
    }
    int_signoff = {
        **missing_signoff,
        "case_id": "BSA_63_INT",
        "reviewer_sign_off": 1,
    }
    other_unresolved_disc = {
        **missing_signoff,
        "case_id": "BSA_63_DISC2",
        "reviewer_sign_off": True,
        "discrepancy_id": "BSA-DISC-002",
        "resolved": False,
    }
    valid_judicial = {
        "case_id": "JUDICIAL_002",
        "chunk_id": "JUDICIAL_002__chunk_0",
        "case_title": "State v. Respondent",
        "court": "Bombay High Court",
        "date": "2024-06-15",
        "bail_outcome": "Rejected",
        "bail_type": "Regular",
        "crime_type": "Forgery",
        "ipc_sections": "468",
        "chunk_text": "Bail rejected due to tampering with electronic evidence.",
        "rrf_score": 0.85,
    }

    with patch("app.retrieve_judgments") as mock_ret:
        mock_ret.return_value = {
            "status": "ok",
            "query": "electronic records bail",
            "active_filters": {},
            "count": 4,
            "results": [missing_signoff, int_signoff, other_unresolved_disc, valid_judicial],
            "no_match_message": None,
            "suggested_relaxations": [],
        }
        resp = client.post("/api/retrieve", json={"query": "electronic records bail", "k": 5})
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] == 1
        assert [r["case_id"] for r in body["results"]] == ["JUDICIAL_002"]

    with patch("app.retrieve_judgments") as mock_ret:
        mock_ret.return_value = {
            "status": "ok",
            "query": "Section 63 BSA electronic records",
            "active_filters": {},
            "count": 3,
            "results": [missing_signoff, int_signoff, other_unresolved_disc],
            "no_match_message": None,
            "suggested_relaxations": [],
        }
        resp = client.post("/api/analyze", json={"query": "Section 63 BSA electronic records", "k": 5})
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "abstained"
        assert body["retrieved_cases"] == []
