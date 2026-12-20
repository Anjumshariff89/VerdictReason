"""Offline unit and security-bypass tests for Phase 3C.2B.3 BSA human review governance."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.bsa_review import (
    ALLOWED_STATUS_TRANSITIONS,
    DiscrepancyRecord,
    HumanReviewRecord,
    resolve_discrepancy,
    transition_review_status,
    validate_review_record,
)

_SAMPLE_HASH = "554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5"


def _sample_record() -> HumanReviewRecord:
    return HumanReviewRecord(
        section_identifier="143",
        chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
        source_page_references="46",
        source_document_hash=_SAMPLE_HASH,
    )


def _sample_discrepancy(*, discrepancy_id: str = "DISC-001") -> DiscrepancyRecord:
    return DiscrepancyRecord(
        discrepancy_id=discrepancy_id,
        section_identifier="143",
        chunk_id="bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",
        category="incorrect_punctuation",
        description="Minor spacing check pending confirmation.",
        reported_by_role="Advocate Reviewer",
        reported_date="2026-12-19",
    )


# ---------------------------------------------------------------------------
# 1. Model-level validation & invariants
# ---------------------------------------------------------------------------


def test_valid_records_across_states() -> None:
    pending = _sample_record()
    assert pending.review_status == "pending_review"

    in_rev = HumanReviewRecord(
        section_identifier="143",
        chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
        source_page_references="46",
        source_document_hash=_SAMPLE_HASH,
        review_status="in_review",
        reviewer_identity_or_role="Legal Reviewer",
        review_date="2026-12-20",
    )
    assert in_rev.review_status == "in_review"

    disc_rec = HumanReviewRecord(
        section_identifier="143",
        chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
        source_page_references="46",
        source_document_hash=_SAMPLE_HASH,
        review_status="discrepancy_found",
        discrepancy_records=(_sample_discrepancy(),),
    )
    assert disc_rec.review_status == "discrepancy_found"

    verified = HumanReviewRecord(
        section_identifier="143",
        chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
        source_page_references="46",
        source_document_hash=_SAMPLE_HASH,
        review_status="human_verified",
        reviewer_identity_or_role="Senior Advocate",
        review_date="2026-12-20",
        verification_evidence="Compared verbatim with India Code PDF p.46",
        reviewer_sign_off=True,
    )
    assert verified.review_status == "human_verified"


def test_direct_construction_and_model_validate_reject_invalid_human_verified() -> None:
    with pytest.raises(ValidationError, match="reviewer_identity_or_role"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="human_verified",
            review_date="2026-12-20",
            verification_evidence="Checked",
            reviewer_sign_off=True,
        )

    with pytest.raises(ValidationError, match="reviewer_sign_off=True"):
        HumanReviewRecord.model_validate(
            {
                "section_identifier": "143",
                "chunk_ids": ["c1"],
                "source_page_references": "46",
                "source_document_hash": _SAMPLE_HASH,
                "review_status": "human_verified",
                "reviewer_identity_or_role": "Advocate",
                "review_date": "2026-12-20",
                "verification_evidence": "Checked",
                "reviewer_sign_off": False,
            }
        )

    with pytest.raises(ValidationError, match="reviewer_sign_off may only be True"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="pending_review",
            reviewer_sign_off=True,
        )

    with pytest.raises(ValidationError, match="at least one DiscrepancyRecord"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="discrepancy_found",
        )


def test_invalid_dates_hashes_whitespace_and_duplicates_rejected() -> None:
    with pytest.raises(ValidationError, match="64-character lowercase SHA-256"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash="not-a-hash",
        )

    for bad_date in ("2026-02-30", "20261220", "20-12-2026"):
        with pytest.raises(ValidationError):
            HumanReviewRecord(
                section_identifier="143",
                chunk_ids=("c1",),
                source_page_references="46",
                source_document_hash=_SAMPLE_HASH,
                review_date=bad_date,
            )

    with pytest.raises(ValidationError, match="non-whitespace"):
        HumanReviewRecord(
            section_identifier="   ",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
        )

    with pytest.raises(ValidationError, match="cannot be empty or whitespace-only"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            verification_evidence="   ",
        )

    with pytest.raises(ValidationError, match="Duplicate chunk_ids"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1", " c1 "),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
        )

    with pytest.raises(ValidationError, match="Duplicate discrepancy_id"):
        HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("c1",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            discrepancy_records=(
                _sample_discrepancy(discrepancy_id="DISC-1"),
                _sample_discrepancy(discrepancy_id="DISC-1"),
            ),
        )


# ---------------------------------------------------------------------------
# 2. Discrepancy lifecycle
# ---------------------------------------------------------------------------


def test_discrepancy_lifecycle_and_resolution_validation() -> None:
    with pytest.raises(ValidationError, match="changing the boolean alone is insufficient"):
        DiscrepancyRecord(
            discrepancy_id="DISC-1",
            section_identifier="143",
            chunk_id="c1",
            category="extraction_error",
            description="Hyphen wrap issue",
            status="open",
            resolved=True,
            reported_by_role="Reviewer",
            reported_date="2026-12-20",
        )

    with pytest.raises(ValidationError, match="Unresolved discrepancy must not carry"):
        DiscrepancyRecord(
            discrepancy_id="DISC-1",
            section_identifier="143",
            chunk_id="c1",
            category="extraction_error",
            description="Hyphen wrap issue",
            status="requires_source_correction",
            resolved=False,
            resolution_notes="Premature note",
            reported_by_role="Reviewer",
            reported_date="2026-12-20",
        )

    with pytest.raises(ValidationError, match="resolution_notes"):
        DiscrepancyRecord(
            discrepancy_id="DISC-1",
            section_identifier="143",
            chunk_id="c1",
            category="extraction_error",
            description="Hyphen wrap issue",
            status="resolved",
            resolved=True,
            reported_by_role="Reviewer",
            reported_date="2026-12-20",
        )

    open_disc = _sample_discrepancy()
    resolved = resolve_discrepancy(
        open_disc,
        resolution_notes="Confirmed against Gazette PDF p.46",
        resolved_by_role="Senior Legal Reviewer",
        resolved_date="2026-12-20",
    )
    assert resolved.status == "resolved"
    assert resolved.resolved is True


# ---------------------------------------------------------------------------
# 3. Transition matrix & reopen governance
# ---------------------------------------------------------------------------


def test_transition_matrix_permitted_and_prohibited_paths() -> None:
    # pending_review -> rejected
    rej = transition_review_status(_sample_record(), "rejected", reviewer_identity_or_role="Reviewer")
    assert rej.review_status == "rejected"

    # rejected -> in_review requires reopen_reason
    with pytest.raises(ValueError, match="reopen_reason"):
        transition_review_status(rej, "in_review", reviewer_identity_or_role="Reviewer")

    reopened = transition_review_status(
        rej,
        "in_review",
        reviewer_identity_or_role="Reviewer",
        review_date="2026-12-20",
        reopen_reason="New official Gazette clarification received",
    )
    assert reopened.review_status == "in_review"

    # in_review -> awaiting_legal_confirmation
    awaiting = transition_review_status(reopened, "awaiting_legal_confirmation")
    assert awaiting.review_status == "awaiting_legal_confirmation"

    # pending_review -> human_verified prohibited
    with pytest.raises(ValueError, match="Disallowed status transition"):
        transition_review_status(
            _sample_record(),
            "human_verified",
            reviewer_identity_or_role="Reviewer",
            review_date="2026-12-20",
            verification_evidence="Checked",
            reviewer_sign_off=True,
        )

    # discrepancy_found -> in_review and discrepancy_found -> rejected
    with_disc = reopened.model_copy(update={"discrepancy_records": (_sample_discrepancy(),)})
    flagged = transition_review_status(with_disc, "discrepancy_found")
    back_to_review = transition_review_status(flagged, "in_review")
    assert back_to_review.review_status == "in_review"
    rejected_from_disc = transition_review_status(flagged, "rejected")
    assert rejected_from_disc.review_status == "rejected"

    # human_verified -> discrepancy_found and human_verified -> rejected clear sign-off
    resolved_disc = resolve_discrepancy(
        _sample_discrepancy(),
        resolution_notes="Confirmed",
        resolved_by_role="Lead",
        resolved_date="2026-12-20",
    )
    verified = transition_review_status(
        reopened.model_copy(update={"discrepancy_records": (resolved_disc,)}),
        "human_verified",
        verification_evidence="Official PDF p.46 matched",
        reviewer_sign_off=True,
    )
    reset_disc = transition_review_status(verified, "discrepancy_found")
    assert reset_disc.reviewer_sign_off is False
    assert reset_disc.verification_evidence is None

    reset_rej = transition_review_status(verified, "rejected")
    assert reset_rej.reviewer_sign_off is False
    assert reset_rej.verification_evidence is None

    # Verify prohibited transitions fail closed
    all_statuses = tuple(ALLOWED_STATUS_TRANSITIONS.keys())
    for dst_status in all_statuses:
        if dst_status not in ALLOWED_STATUS_TRANSITIONS["pending_review"]:
            with pytest.raises(ValueError, match="Disallowed status transition"):
                transition_review_status(_sample_record(), dst_status)


# ---------------------------------------------------------------------------
# 4. Bypass resistance & immutability
# ---------------------------------------------------------------------------


def test_bypass_resistance_frozen_model_copy_and_json_roundtrip() -> None:
    rec = _sample_record()

    # Direct assignment blocked by frozen=True
    with pytest.raises(ValidationError):
        rec.review_status = "human_verified"  # type: ignore[misc]

    # Nested collection immutability
    assert isinstance(rec.chunk_ids, tuple)
    assert isinstance(rec.discrepancy_records, tuple)
    with pytest.raises(AttributeError):
        rec.discrepancy_records.append(_sample_discrepancy())  # type: ignore[attr-defined]

    # model_copy(update=...) bypass caught at validation & transition boundaries
    tampered_status = rec.model_copy(update={"review_status": "human_verified"})
    with pytest.raises(ValidationError, match="reviewer_identity_or_role"):
        validate_review_record(tampered_status)
    with pytest.raises(ValidationError, match="reviewer_identity_or_role"):
        transition_review_status(tampered_status, "rejected")

    tampered_signoff = rec.model_copy(update={"reviewer_sign_off": True})
    with pytest.raises(ValidationError, match="reviewer_sign_off may only be True"):
        transition_review_status(tampered_signoff, "in_review")

    # Original record remains unchanged after valid transition
    next_rec = transition_review_status(
        rec,
        "in_review",
        reviewer_identity_or_role="Reviewer",
        review_date="2026-12-20",
    )
    assert rec.review_status == "pending_review"
    assert next_rec.review_status == "in_review"

    # JSON serialization round-trip preserves exact state
    raw_json = next_rec.model_dump_json()
    reloaded = HumanReviewRecord.model_validate_json(raw_json)
    assert reloaded == next_rec


# ---------------------------------------------------------------------------
# 5. Phase 3C.2B.5 — Complete matrix, bypass, JSON, reopen & immutability tests
# ---------------------------------------------------------------------------


def _record_in_state(status: str) -> HumanReviewRecord:
    resolved_disc = resolve_discrepancy(
        _sample_discrepancy(),
        resolution_notes="Confirmed against India Code PDF p.46",
        resolved_by_role="Lead Reviewer",
        resolved_date="2026-12-20",
    )
    if status == "pending_review":
        return _sample_record()
    if status == "in_review":
        return HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="in_review",
            reviewer_identity_or_role="Legal Reviewer",
            review_date="2026-12-20",
            discrepancy_records=(resolved_disc,),
        )
    if status == "discrepancy_found":
        return HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="discrepancy_found",
            reviewer_identity_or_role="Legal Reviewer",
            review_date="2026-12-20",
            discrepancy_records=(_sample_discrepancy(),),
        )
    if status == "awaiting_legal_confirmation":
        return HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="awaiting_legal_confirmation",
            reviewer_identity_or_role="Legal Reviewer",
            review_date="2026-12-20",
            discrepancy_records=(resolved_disc,),
        )
    if status == "human_verified":
        return HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="human_verified",
            reviewer_identity_or_role="Senior Advocate",
            review_date="2026-12-20",
            verification_evidence="Verified against India Code PDF p.46",
            discrepancy_records=(resolved_disc,),
            reviewer_sign_off=True,
        )
    if status == "rejected":
        return HumanReviewRecord(
            section_identifier="143",
            chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
            source_page_references="46",
            source_document_hash=_SAMPLE_HASH,
            review_status="rejected",
            reviewer_identity_or_role="Legal Reviewer",
            review_date="2026-12-20",
        )
    raise AssertionError(f"Unexpected test status: {status}")


def test_complete_36_pair_transition_matrix_and_invalid_target() -> None:
    all_states = tuple(ALLOWED_STATUS_TRANSITIONS.keys())
    permitted_count = 0
    prohibited_count = 0

    for src in all_states:
        for dst in all_states:
            rec = _record_in_state(src)
            if dst in ALLOWED_STATUS_TRANSITIONS[src]:
                permitted_count += 1
                updated = transition_review_status(
                    rec,
                    dst,
                    reviewer_identity_or_role="Senior Reviewer",
                    review_date="2026-12-20",
                    verification_evidence="Verified against India Code PDF p.46",
                    reopen_reason="Reopened for verification",
                    reviewer_sign_off=(dst == "human_verified"),
                )
                assert updated.review_status == dst
                assert rec.review_status == src
            else:
                prohibited_count += 1
                with pytest.raises(ValueError, match="Disallowed status transition"):
                    transition_review_status(
                        rec,
                        dst,
                        reviewer_identity_or_role="Senior Reviewer",
                        review_date="2026-12-20",
                        verification_evidence="Verified against India Code PDF p.46",
                        reopen_reason="Reopened for verification",
                        reviewer_sign_off=True,
                    )

    assert permitted_count == 16
    assert prohibited_count == 20

    with pytest.raises(ValidationError):
        transition_review_status(_sample_record(), "approved")  # type: ignore[arg-type]


def test_deep_model_copy_and_nested_discrepancy_bypass_rejected_at_boundaries() -> None:
    rec = _sample_record()
    disc = _sample_discrepancy()

    # deep=True model_copy top-level status & sign-off tampering
    deep_status = rec.model_copy(update={"review_status": "human_verified"}, deep=True)
    with pytest.raises(ValidationError):
        validate_review_record(deep_status)
    with pytest.raises(ValidationError):
        transition_review_status(deep_status, "rejected")

    deep_signoff = rec.model_copy(update={"reviewer_sign_off": True}, deep=True)
    with pytest.raises(ValidationError):
        validate_review_record(deep_signoff)
    with pytest.raises(ValidationError):
        transition_review_status(deep_signoff, "in_review")

    # Nested DiscrepancyRecord tampering caught across all workflow boundaries
    tampered_disc = disc.model_copy(update={"resolved": True}, deep=True)
    nested_tampered = rec.model_copy(update={"discrepancy_records": (tampered_disc,)}, deep=True)
    with pytest.raises(ValidationError, match="changing the boolean alone is insufficient"):
        validate_review_record(nested_tampered)
    with pytest.raises(ValidationError, match="changing the boolean alone is insufficient"):
        transition_review_status(nested_tampered, "in_review")
    with pytest.raises(ValidationError, match="changing the boolean alone is insufficient"):
        resolve_discrepancy(
            tampered_disc,
            resolution_notes="Confirmed",
            resolved_by_role="Lead",
            resolved_date="2026-12-20",
        )


def test_json_validation_roundtrip_and_malformed_payloads() -> None:
    import json

    valid = _record_in_state("human_verified")
    reloaded = HumanReviewRecord.model_validate_json(valid.model_dump_json())
    assert reloaded == valid

    base_payload = json.loads(valid.model_dump_json())

    # Missing reviewer information for human_verified
    no_reviewer = dict(base_payload, reviewer_identity_or_role=None)
    with pytest.raises(ValidationError, match="reviewer_identity_or_role"):
        HumanReviewRecord.model_validate_json(json.dumps(no_reviewer))

    # Inconsistent discrepancy metadata (resolved=True while status=open)
    bad_disc_payload = dict(
        base_payload,
        discrepancy_records=[
            {
                "discrepancy_id": "DISC-BAD",
                "section_identifier": "143",
                "chunk_id": "c1",
                "category": "extraction_error",
                "description": "Inconsistent metadata",
                "status": "open",
                "reported_by_role": "Reviewer",
                "reported_date": "2026-12-20",
                "resolved": True,
            }
        ],
    )
    with pytest.raises(ValidationError, match="changing the boolean alone is insufficient"):
        HumanReviewRecord.model_validate_json(json.dumps(bad_disc_payload))

    # Invalid status value
    bad_status = dict(base_payload, review_status="approved")
    with pytest.raises(ValidationError):
        HumanReviewRecord.model_validate_json(json.dumps(bad_status))

    # Invalid SHA-256 value
    bad_hash = dict(base_payload, source_document_hash="xyz123")
    with pytest.raises(ValidationError, match="64-character lowercase SHA-256"):
        HumanReviewRecord.model_validate_json(json.dumps(bad_hash))


def test_reopen_rejected_record_requires_non_whitespace_reason_and_reviewer() -> None:
    rejected = HumanReviewRecord(
        section_identifier="143",
        chunk_ids=("bsa_2023_act47__as_on_2025-10-06__sec_143__part_0",),
        source_page_references="46",
        source_document_hash=_SAMPLE_HASH,
        review_status="rejected",
    )

    for bad_reason in (None, "", "   "):
        with pytest.raises(ValueError, match="reopen_reason"):
            transition_review_status(
                rejected,
                "in_review",
                reviewer_identity_or_role="Legal Reviewer",
                reopen_reason=bad_reason,
            )

    for bad_reviewer in (None, "", "   "):
        with pytest.raises(ValueError, match="reviewer_identity_or_role"):
            transition_review_status(
                rejected,
                "in_review",
                reviewer_identity_or_role=bad_reviewer,
                reopen_reason="Official corrigendum published",
            )

    reopened = transition_review_status(
        rejected,
        "in_review",
        reviewer_identity_or_role="Legal Reviewer",
        review_date="2026-12-20",
        reopen_reason="Official corrigendum published",
    )
    assert reopened.review_status == "in_review"
    assert reopened.reopen_reason == "Official corrigendum published"


def test_immutability_resolved_discrepancy_lock_and_signoff_workflow_safety() -> None:
    rec = _sample_record()
    in_rev = transition_review_status(
        rec,
        "in_review",
        reviewer_identity_or_role="Reviewer",
        review_date="2026-12-20",
        reviewer_sign_off=True,  # must never remain True outside human_verified
    )
    assert rec.review_status == "pending_review"
    assert in_rev.reviewer_sign_off is False
    assert isinstance(in_rev.chunk_ids, tuple)
    assert isinstance(in_rev.discrepancy_records, tuple)

    with pytest.raises(ValidationError, match="reviewer_sign_off=True"):
        transition_review_status(
            in_rev,
            "human_verified",
            verification_evidence="Verified against India Code PDF p.46",
            reviewer_sign_off=False,
        )

    resolved = resolve_discrepancy(
        _sample_discrepancy(),
        resolution_notes="Confirmed",
        resolved_by_role="Lead",
        resolved_date="2026-12-20",
    )
    with pytest.raises(ValueError, match="already resolved"):
        resolve_discrepancy(
            resolved,
            resolution_notes="Re-resolving",
            resolved_by_role="Lead",
            resolved_date="2026-12-20",
        )


# ---------------------------------------------------------------------------
# 6. Phase 3C.9 — Future dates, placeholders, types & template compatibility
# ---------------------------------------------------------------------------


def test_future_dates_and_placeholders_rejected() -> None:
    from datetime import date, timedelta

    tomorrow = (date.today() + timedelta(days=2)).isoformat()

    for bad_date in (tomorrow, "2099-01-01"):
        with pytest.raises(ValidationError, match="cannot be in the future"):
            HumanReviewRecord(
                section_identifier="143",
                chunk_ids=("c1",),
                source_page_references="46",
                source_document_hash=_SAMPLE_HASH,
                review_date=bad_date,
            )

        with pytest.raises(ValidationError, match="cannot be in the future"):
            DiscrepancyRecord(
                discrepancy_id="DISC-FUT",
                section_identifier="143",
                chunk_id="c1",
                category="incorrect_punctuation",
                description="Future reported date test",
                reported_by_role="Legal Reviewer",
                reported_date=bad_date,
            )

    for placeholder in ("TBD", "UNKNOWN", "N/A", "na", "none", "TODO", "pending", "---"):
        with pytest.raises(ValidationError, match="placeholder value"):
            HumanReviewRecord(
                section_identifier="143",
                chunk_ids=("c1",),
                source_page_references="46",
                source_document_hash=_SAMPLE_HASH,
                reviewer_identity_or_role=placeholder,
            )

        with pytest.raises(ValidationError, match="placeholder value"):
            HumanReviewRecord(
                section_identifier="143",
                chunk_ids=("c1",),
                source_page_references="46",
                source_document_hash=_SAMPLE_HASH,
                verification_evidence=placeholder,
            )

        with pytest.raises(ValidationError, match="placeholder value"):
            resolve_discrepancy(
                _sample_discrepancy(),
                resolution_notes=placeholder,
                resolved_by_role="Senior Reviewer",
                resolved_date="2026-12-20",
            )


def test_missing_mandatory_fields_and_incorrect_types_rejected() -> None:
    with pytest.raises(ValidationError):
        HumanReviewRecord.model_validate({"section_identifier": "143"})

    with pytest.raises(ValidationError):
        HumanReviewRecord.model_validate(
            {
                "section_identifier": "143",
                "chunk_ids": "c1",  # must be sequence, not bare string
                "source_page_references": "46",
                "source_document_hash": _SAMPLE_HASH,
            }
        )

    with pytest.raises(ValidationError):
        HumanReviewRecord.model_validate(
            {
                "section_identifier": "143",
                "chunk_ids": ["c1"],
                "source_page_references": "46",
                "source_document_hash": _SAMPLE_HASH,
                "reviewer_sign_off": "not-a-bool",
            }
        )


def test_review_packet_template_direct_model_compatibility() -> None:
    import json
    from pathlib import Path

    tpl_path = Path(__file__).resolve().parents[2] / "docs" / "BSA_REVIEW_PACKET_TEMPLATE.json"
    tpl = json.loads(tpl_path.read_text(encoding="utf-8"))

    # 1. Discrepancy adjudication template validates directly as DiscrepancyRecord
    disc = DiscrepancyRecord.model_validate(tpl["discrepancy_adjudication_template"])
    assert disc.discrepancy_id == "BSA-DISC-001"
    assert disc.status == "awaiting_legal_confirmation"
    assert disc.resolved is False

    # 2. Entry review packet template validates directly as HumanReviewRecord once populated
    entry_payload = dict(tpl["entry_review_packet_template"])
    entry_payload["section_identifier"] = "143"
    entry_payload["chunk_ids"] = ["bsa_2023_act47__as_on_2025-10-06__sec_143__part_0"]
    entry_payload["source_page_references"] = "46"
    entry_payload["discrepancy_records"] = [tpl["discrepancy_adjudication_template"]]

    rec = HumanReviewRecord.model_validate(entry_payload)
    assert rec.review_status == "pending_review"
    assert rec.reviewer_sign_off is False

    # 3. Unresolved BSA-DISC-001 blocks human_verified until resolved
    in_rev = transition_review_status(
        rec,
        "in_review",
        reviewer_identity_or_role="Qualified Legal Reviewer",
        review_date="2026-12-20",
    )
    with pytest.raises(ValidationError, match="unresolved discrepancies"):
        transition_review_status(
            in_rev,
            "human_verified",
            verification_evidence="India Code PDF p.46",
            reviewer_sign_off=True,
        )


# ---------------------------------------------------------------------------
# 7. Phase 3C.11 — Extra-forbid, strict bool, and evidence min-length tests
# ---------------------------------------------------------------------------


def test_unknown_and_misspelled_fields_forbidden_top_level_and_nested() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        HumanReviewRecord.model_validate(
            {
                "section_identifier": "143",
                "chunk_ids": ["c1"],
                "source_page_references": "46",
                "source_document_hash": _SAMPLE_HASH,
                "unknown_field": "should_fail",
            }
        )

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        HumanReviewRecord.model_validate(
            {
                "section_identifier": "143",
                "chunk_ids": ["c1"],
                "source_page_references": "46",
                "source_document_hash": _SAMPLE_HASH,
                "reviewer_id": "misspelled_legacy_field",
            }
        )

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        DiscrepancyRecord.model_validate(
            {
                "discrepancy_id": "DISC-EXTRA",
                "section_identifier": "143",
                "chunk_id": "c1",
                "category": "incorrect_punctuation",
                "description": "Extra field check",
                "reported_by_role": "Legal Reviewer",
                "reported_date": "2026-12-20",
                "misspelled_note": "should_fail",
            }
        )

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        HumanReviewRecord.model_validate(
            {
                "section_identifier": "143",
                "chunk_ids": ["c1"],
                "source_page_references": "46",
                "source_document_hash": _SAMPLE_HASH,
                "discrepancy_records": [
                    {
                        "discrepancy_id": "DISC-NESTED",
                        "section_identifier": "143",
                        "chunk_id": "c1",
                        "category": "incorrect_punctuation",
                        "description": "Nested extra field check",
                        "reported_by_role": "Legal Reviewer",
                        "reported_date": "2026-12-20",
                        "unexpected_nested": 123,
                    }
                ],
            }
        )


def test_strict_boolean_enforced_for_sign_off_and_resolved() -> None:
    for bad_bool in ("true", "false", 1, 0, None):
        with pytest.raises(ValidationError):
            HumanReviewRecord.model_validate(
                {
                    "section_identifier": "143",
                    "chunk_ids": ["c1"],
                    "source_page_references": "46",
                    "source_document_hash": _SAMPLE_HASH,
                    "reviewer_sign_off": bad_bool,
                }
            )

        with pytest.raises(ValidationError):
            DiscrepancyRecord.model_validate(
                {
                    "discrepancy_id": "DISC-BOOL",
                    "section_identifier": "143",
                    "chunk_id": "c1",
                    "category": "incorrect_punctuation",
                    "description": "Strict bool check",
                    "reported_by_role": "Legal Reviewer",
                    "reported_date": "2026-12-20",
                    "resolved": bad_bool,
                }
            )


def test_short_verification_evidence_and_resolution_notes_rejected() -> None:
    for short_val in ("x", "ok", "1234"):
        with pytest.raises(ValidationError, match="at least 5 non-whitespace"):
            HumanReviewRecord(
                section_identifier="143",
                chunk_ids=("c1",),
                source_page_references="46",
                source_document_hash=_SAMPLE_HASH,
                verification_evidence=short_val,
            )

        with pytest.raises(ValidationError, match="at least 5 non-whitespace"):
            resolve_discrepancy(
                _sample_discrepancy(),
                resolution_notes=short_val,
                resolved_by_role="Senior Reviewer",
                resolved_date="2026-12-20",
            )
