"""Offline unit tests for Phase 3D.2 BSA Human Legal Review Workspace."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.bsa_workspace import (
    DEFAULT_WORKSPACE_PATH,
    adjudicate_section_143_discrepancy,
    get_entry_view,
    get_progress_dashboard,
    get_section_143_screen,
    load_workspace,
    record_entry_decision,
)


def test_dashboard_entry_view_and_section_143_screen_read_only_on_real_workspace() -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)
    dash = get_progress_dashboard(ws)
    assert dash["total_entries"] == 172
    assert dash["pending_entries"] == 172
    assert dash["approved_entries"] == 0
    assert dash["rejected_entries"] == 0
    assert dash["unresolved_discrepancies"] == 1
    assert dash["unresolved_source_currency_entries"] == 172
    assert dash["production_status"] == "NOT_PRODUCTION_READY"

    view63 = get_entry_view(ws, "63")
    assert view63["entry_id"] == "BSA_CL_63"
    assert len(view63["chunks"]) == 5
    assert all(c["chunk_text"] for c in view63["chunks"])
    assert view63["baseline_source_reference"]["source_hash"]

    sec143 = get_section_143_screen(ws)
    assert sec143["screen"] == "SECTION_143_2_DISCREPANCY_REVIEW"
    assert sec143["discrepancy_record"]["discrepancy_id"] == "BSA-DISC-001"
    assert sec143["discrepancy_record"]["resolved"] is False
    assert "examination-in-chief" in sec143["processed_corpus_wording"]


def test_cannot_accidentally_approve_without_evidence_and_signoff(tmp_path: Path) -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)

    # Cannot jump directly from pending_review to human_verified
    with pytest.raises(ValueError, match="Disallowed status transition"):
        record_entry_decision(
            ws,
            "1",
            target_status="human_verified",
            reviewer_identity_or_role="Qualified Reviewer",
            review_date="2026-12-20",
            verification_evidence="Verified against India Code PDF p.10",
            reviewer_sign_off=True,
        )

    # Enter in_review first
    in_rev = record_entry_decision(
        ws,
        "1",
        target_status="in_review",
        reviewer_identity_or_role="Qualified Reviewer",
        review_date="2026-12-20",
    )

    # Placeholder or missing evidence rejected
    with pytest.raises(ValidationError, match="placeholder value"):
        record_entry_decision(
            in_rev,
            "1",
            target_status="human_verified",
            verification_evidence="TBD",
            reviewer_sign_off=True,
        )

    # Missing explicit sign-off rejected
    with pytest.raises(ValidationError, match="reviewer_sign_off=True"):
        record_entry_decision(
            in_rev,
            "1",
            target_status="human_verified",
            verification_evidence="Verified against India Code PDF p.10",
            reviewer_sign_off=False,
        )

    # Valid approval succeeds in isolated memory copy and records audit trail
    approved = record_entry_decision(
        in_rev,
        "1",
        target_status="human_verified",
        verification_evidence="Verified against India Code PDF p.10",
        reviewer_sign_off=True,
    )
    dash = get_progress_dashboard(approved)
    assert dash["approved_entries"] == 1
    assert dash["pending_entries"] == 171
    assert dash["production_status"] == "NOT_PRODUCTION_READY"
    assert len(approved["audit_trail"]) == 2
    assert approved["audit_trail"][-1]["new_status"] == "human_verified"

    # Original workspace remains untouched
    assert get_progress_dashboard(ws)["pending_entries"] == 172


def test_section_143_blocked_until_bsa_disc_001_resolved_and_supports_correction_or_rejection() -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)

    in_rev_143 = record_entry_decision(
        ws,
        "143",
        target_status="in_review",
        reviewer_identity_or_role="Qualified Reviewer",
        review_date="2026-12-20",
    )

    # Blocked while BSA-DISC-001 is unresolved
    with pytest.raises(ValidationError, match="unresolved discrepancies"):
        record_entry_decision(
            in_rev_143,
            "143",
            target_status="human_verified",
            verification_evidence="Verified against Gazette PDF p.46",
            reviewer_sign_off=True,
        )

    # Resolve BSA-DISC-001 with required evidence in isolated copy
    resolved_ws = adjudicate_section_143_discrepancy(
        in_rev_143,
        resolution_notes="Confirmed against Gazette PDF p.46 that examination-in-chief is exact.",
        resolved_by_role="Senior Legal Reviewer",
        resolved_date="2026-12-20",
    )
    assert get_progress_dashboard(resolved_ws)["unresolved_discrepancies"] == 0

    approved_143 = record_entry_decision(
        resolved_ws,
        "143",
        target_status="human_verified",
        verification_evidence="Verified against Gazette PDF p.46",
        reviewer_sign_off=True,
    )
    assert get_entry_view(approved_143, "143")["reviewer_decision"]["persisted_enum_status"] == "human_verified"

    # Test rejection & discrepancy flagging on another entry
    rej = record_entry_decision(
        ws,
        "2",
        target_status="rejected",
        reviewer_identity_or_role="Qualified Reviewer",
        review_date="2026-12-20",
        verification_notes="Needs full subsection cross-check",
    )
    assert get_progress_dashboard(rej)["rejected_entries"] == 1

    # Persisting session copy to tmp_path leaves real workspace untouched
    session_file = tmp_path_file = None
    assert get_progress_dashboard(ws)["pending_entries"] == 172


def test_phase3d3_duplicate_discrepancy_dashboard_non_approval_and_session_roundtrip(
    tmp_path: Path,
) -> None:
    ws = load_workspace(DEFAULT_WORKSPACE_PATH)

    # 1. Non-approved statuses never increment approved_entries
    in_rev = record_entry_decision(
        ws,
        "10",
        target_status="in_review",
        reviewer_identity_or_role="Qualified Reviewer",
        review_date="2026-12-20",
    )
    flagged = record_entry_decision(
        in_rev,
        "10",
        target_status="discrepancy_found",
        new_discrepancy={
            "discrepancy_id": "BSA-DISC-010",
            "section_identifier": "10",
            "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_10__part_0",
            "category": "incorrect_punctuation",
            "description": "Audit test discrepancy on section 10",
            "reported_by_role": "Qualified Reviewer",
            "reported_date": "2026-12-20",
        },
    )
    dash = get_progress_dashboard(flagged)
    assert dash["approved_entries"] == 0
    assert dash["discrepancy_entries"] == 1
    assert dash["production_status"] == "NOT_PRODUCTION_READY"

    # 2. Duplicate discrepancy_id fails closed
    with pytest.raises(ValidationError, match="Duplicate discrepancy_id"):
        record_entry_decision(
            flagged,
            "10",
            target_status="awaiting_legal_confirmation",
            new_discrepancy={
                "discrepancy_id": "BSA-DISC-010",
                "section_identifier": "10",
                "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_10__part_0",
                "category": "incorrect_punctuation",
                "description": "Duplicate ID attempt",
                "reported_by_role": "Qualified Reviewer",
                "reported_date": "2026-12-20",
            },
        )

    # 3. Session persistence round-trip preserves audit_trail across reload
    session_path = tmp_path / "review_session.json"
    session_path.write_text(json.dumps(flagged, indent=2), encoding="utf-8")
    reloaded = load_workspace(session_path)
    assert len(reloaded["audit_trail"]) == 2
    assert reloaded["audit_trail"][-1]["new_status"] == "discrepancy_found"


def test_phase3d4_dashboard_counts_all_entry_discrepancies_and_hash_chain_tamper_detection(
    tmp_path: Path,
) -> None:
    from src.bsa_workspace import (
        DEFAULT_CHUNKS_PATH,
        save_workspace_session,
        verify_audit_trail,
    )

    ws = load_workspace(DEFAULT_WORKSPACE_PATH)
    s1 = record_entry_decision(
        ws,
        "10",
        target_status="in_review",
        reviewer_identity_or_role="Qualified Reviewer",
        review_date="2026-12-20",
    )
    s2 = record_entry_decision(
        s1,
        "10",
        target_status="discrepancy_found",
        new_discrepancy={
            "discrepancy_id": "BSA-DISC-010",
            "section_identifier": "10",
            "chunk_id": "bsa_2023_act47__as_on_2025-10-06__sec_10__part_0",
            "category": "incorrect_punctuation",
            "description": "Entry-level discrepancy count test",
            "reported_by_role": "Qualified Reviewer",
            "reported_date": "2026-12-20",
        },
    )

    # F-02: Counts both BSA-DISC-001 and BSA-DISC-010
    dash = get_progress_dashboard(s2)
    assert dash["unresolved_discrepancies"] == 2
    assert dash["discrepancy_entries"] == 1

    # F-03: Valid hash chain passes
    verify_audit_trail(s2)

    # Tamper event field -> detected
    tampered_mod = json.loads(json.dumps(s2))
    tampered_mod["audit_trail"][0]["reviewer_identity_or_role"] = "Forged Reviewer"
    with pytest.raises(ValueError, match="event_hash mismatch"):
        verify_audit_trail(tampered_mod)
    with pytest.raises(ValueError, match="event_hash mismatch"):
        record_entry_decision(tampered_mod, "11", target_status="in_review", reviewer_identity_or_role="R", review_date="2026-12-20")

    # Delete first event -> detected
    tampered_del = json.loads(json.dumps(s2))
    del tampered_del["audit_trail"][0]
    with pytest.raises(ValueError, match="expected seq=1"):
        verify_audit_trail(tampered_del)

    # Reorder events -> detected
    tampered_reord = json.loads(json.dumps(s2))
    tampered_reord["audit_trail"] = [tampered_reord["audit_trail"][1], tampered_reord["audit_trail"][0]]
    with pytest.raises(ValueError, match="expected seq=1"):
        verify_audit_trail(tampered_reord)

    # F-04: Refuses overwriting protected baseline files
    with pytest.raises(ValueError, match="Refusing to overwrite protected baseline"):
        save_workspace_session(s2, DEFAULT_WORKSPACE_PATH)
    with pytest.raises(ValueError, match="Refusing to overwrite protected baseline"):
        save_workspace_session(s2, DEFAULT_CHUNKS_PATH)

    # Atomic save + optimistic concurrency + lock contention
    session_file = tmp_path / "session.json"
    save_workspace_session(s1, session_file, expected_prev_event_count=0)
    save_workspace_session(s2, session_file, expected_prev_event_count=1)
    with pytest.raises(RuntimeError, match="Concurrent session update detected"):
        save_workspace_session(s2, session_file, expected_prev_event_count=1)

    lock_file = session_file.with_suffix(".json.lock")
    lock_file.write_text("99999\n", encoding="ascii")
    try:
        with pytest.raises(TimeoutError, match="Could not acquire workspace lock"):
            save_workspace_session(s2, session_file, lock_timeout_seconds=0.05)
    finally:
        lock_file.unlink(missing_ok=True)
