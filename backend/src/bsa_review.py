"""Phase 3C.2B.3: Hardened Offline BSA Human Legal Review Governance.

This module is strictly offline governance tooling. It does NOT modify statutory chunk text,
source PDFs, mappings, or production retrieval/API behavior, and it never performs automatic
promotion to `human_verified`.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
import re
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    TypeAdapter,
    field_validator,
    model_validator,
)

ReviewWorkflowStatus = Literal[
    "pending_review",
    "in_review",
    "discrepancy_found",
    "awaiting_legal_confirmation",
    "human_verified",
    "rejected",
]

DiscrepancyCategory = Literal[
    "extraction_error",
    "missing_statutory_text",
    "incorrect_punctuation",
    "incorrect_section_title",
    "page_provenance_discrepancy",
    "amendment_related_difference",
    "schedule_certificate_discrepancy",
    "unresolved_legal_interpretation_issue",
]

DiscrepancyStatus = Literal[
    "open",
    "awaiting_legal_confirmation",
    "requires_source_correction",
    "resolved",
]

_REVIEW_STATUS_ADAPTER = TypeAdapter(ReviewWorkflowStatus)
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

ALLOWED_STATUS_TRANSITIONS: dict[ReviewWorkflowStatus, frozenset[ReviewWorkflowStatus]] = {
    "pending_review": frozenset({"in_review", "rejected"}),
    "in_review": frozenset(
        {"discrepancy_found", "awaiting_legal_confirmation", "human_verified", "rejected"}
    ),
    "discrepancy_found": frozenset({"awaiting_legal_confirmation", "in_review", "rejected"}),
    "awaiting_legal_confirmation": frozenset(
        {"in_review", "discrepancy_found", "human_verified", "rejected"}
    ),
    "human_verified": frozenset({"discrepancy_found", "rejected"}),
    "rejected": frozenset({"in_review"}),
}


_PLACEHOLDER_VALUES: frozenset[str] = frozenset(
    {
        "tbd",
        "unknown",
        "n/a",
        "na",
        "none",
        "null",
        "placeholder",
        "todo",
        "pending",
        "xxx",
        "---",
        "-",
    }
)


def _validate_iso_date(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not _ISO_DATE_RE.match(cleaned):
        raise ValueError(f"{field_name} must be strict ISO YYYY-MM-DD")
    parsed = date.fromisoformat(cleaned)
    max_today = max(date.today(), datetime.now(timezone.utc).date())
    if parsed > max_today:
        raise ValueError(f"{field_name} cannot be in the future: {cleaned}")
    return cleaned


def _reject_placeholder(cleaned: str, field_name: str) -> str:
    normalized = re.sub(r"\s+", " ", cleaned).casefold().strip(". ")
    if normalized in _PLACEHOLDER_VALUES:
        raise ValueError(f"{field_name} cannot be a placeholder value ({cleaned!r})")
    return cleaned


def _clean_required_str(value: str, field_name: str, *, min_len: int = 1) -> str:
    cleaned = value.strip()
    if len(cleaned) < min_len:
        raise ValueError(f"{field_name} must contain at least {min_len} non-whitespace character(s)")
    return cleaned


def _clean_optional_str(value: str | None, field_name: str) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty or whitespace-only when provided")
    return cleaned


class DiscrepancyRecord(BaseModel):
    """Separately tracked discrepancy found during human legal review (never mutates source text)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    discrepancy_id: str
    section_identifier: str
    chunk_id: str
    category: DiscrepancyCategory
    description: str
    status: DiscrepancyStatus = "open"
    amendment_or_corrigendum_reference: str | None = None
    reported_by_role: str
    reported_date: str
    resolved: StrictBool = False
    resolution_notes: str | None = None
    resolved_by_role: str | None = None
    resolved_date: str | None = None

    @field_validator("discrepancy_id", "section_identifier", "chunk_id", "reported_by_role")
    @classmethod
    def _check_required_fields(cls, v: str, info) -> str:
        cleaned = _clean_required_str(v, info.field_name)
        if info.field_name == "reported_by_role":
            return _reject_placeholder(cleaned, info.field_name)
        return cleaned

    @field_validator("description")
    @classmethod
    def _check_description(cls, v: str) -> str:
        return _clean_required_str(v, "description", min_len=5)

    @field_validator(
        "amendment_or_corrigendum_reference",
        "resolution_notes",
        "resolved_by_role",
    )
    @classmethod
    def _check_optional_fields(cls, v: str | None, info) -> str | None:
        cleaned = _clean_optional_str(v, info.field_name)
        if cleaned is not None and info.field_name in {"resolution_notes", "resolved_by_role"}:
            cleaned = _reject_placeholder(cleaned, info.field_name)
            if info.field_name == "resolution_notes":
                cleaned = _clean_required_str(cleaned, info.field_name, min_len=5)
        return cleaned

    @field_validator("reported_date")
    @classmethod
    def _check_reported_date(cls, v: str) -> str:
        return _validate_iso_date(v, "reported_date")

    @field_validator("resolved_date")
    @classmethod
    def _check_resolved_date(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_iso_date(v, "resolved_date")

    @model_validator(mode="after")
    def _check_discrepancy_lifecycle(self) -> DiscrepancyRecord:
        if self.status == "resolved" and not self.resolved:
            raise ValueError("resolved must be True when discrepancy status is 'resolved'")
        if self.resolved and self.status != "resolved":
            raise ValueError(
                "Discrepancy status must be 'resolved' when resolved=True; "
                "changing the boolean alone is insufficient"
            )
        if self.status == "resolved":
            if not self.resolution_notes:
                raise ValueError("Resolved discrepancy requires non-empty resolution_notes")
            if not self.resolved_by_role:
                raise ValueError("Resolved discrepancy requires non-empty resolved_by_role")
            if not self.resolved_date:
                raise ValueError("Resolved discrepancy requires valid resolved_date")
        else:
            if self.resolution_notes or self.resolved_by_role or self.resolved_date:
                raise ValueError(
                    "Unresolved discrepancy must not carry completed resolution metadata"
                )
        return self


def resolve_discrepancy(
    discrepancy: DiscrepancyRecord,
    *,
    resolution_notes: str,
    resolved_by_role: str,
    resolved_date: str,
) -> DiscrepancyRecord:
    """Revalidate and transition a discrepancy record to `resolved` with audit metadata."""
    validated = DiscrepancyRecord.model_validate(discrepancy.model_dump(mode="python"))
    if validated.status == "resolved":
        raise ValueError(f"Discrepancy {validated.discrepancy_id!r} is already resolved")
    payload = validated.model_dump(mode="python")
    payload.update(
        {
            "status": "resolved",
            "resolved": True,
            "resolution_notes": resolution_notes,
            "resolved_by_role": resolved_by_role,
            "resolved_date": resolved_date,
        }
    )
    return DiscrepancyRecord.model_validate(payload)


class HumanReviewRecord(BaseModel):
    """Audit-ready human legal review record for one BSA section or Schedule part."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    section_identifier: str
    chunk_ids: tuple[str, ...] = Field(..., min_length=1)
    source_page_references: str
    source_document_hash: str
    review_status: ReviewWorkflowStatus = "pending_review"
    reviewer_identity_or_role: str | None = None
    review_date: str | None = None
    verification_notes: str | None = None
    verification_evidence: str | None = None
    discrepancy_records: tuple[DiscrepancyRecord, ...] = Field(default_factory=tuple)
    amendment_or_corrigendum_reference: str | None = None
    reopen_reason: str | None = None
    reviewer_sign_off: StrictBool = False

    @field_validator("section_identifier", "source_page_references")
    @classmethod
    def _check_required_strs(cls, v: str, info) -> str:
        return _clean_required_str(v, info.field_name)

    @field_validator("chunk_ids")
    @classmethod
    def _check_chunk_ids(cls, v: tuple[str, ...]) -> tuple[str, ...]:
        if not v:
            raise ValueError("chunk_ids must contain at least one chunk ID")
        cleaned = tuple(_clean_required_str(item, "chunk_ids[]") for item in v)
        if len(set(cleaned)) != len(cleaned):
            raise ValueError("Duplicate chunk_ids are not permitted")
        return cleaned

    @field_validator("discrepancy_records")
    @classmethod
    def _check_unique_discrepancies(
        cls, v: tuple[DiscrepancyRecord, ...]
    ) -> tuple[DiscrepancyRecord, ...]:
        ids = [d.discrepancy_id for d in v]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate discrepancy_id values are not permitted in one review record")
        return v

    @field_validator(
        "reviewer_identity_or_role",
        "verification_notes",
        "verification_evidence",
        "amendment_or_corrigendum_reference",
        "reopen_reason",
    )
    @classmethod
    def _check_optional_strs(cls, v: str | None, info) -> str | None:
        cleaned = _clean_optional_str(v, info.field_name)
        if cleaned is not None and info.field_name in {
            "reviewer_identity_or_role",
            "verification_evidence",
            "reopen_reason",
        }:
            cleaned = _reject_placeholder(cleaned, info.field_name)
            if info.field_name == "verification_evidence":
                cleaned = _clean_required_str(cleaned, info.field_name, min_len=5)
        return cleaned

    @field_validator("source_document_hash")
    @classmethod
    def _check_hash(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not _SHA256_RE.match(cleaned):
            raise ValueError("source_document_hash must be a 64-character lowercase SHA-256 hex digest")
        return cleaned

    @field_validator("review_date")
    @classmethod
    def _check_review_date(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_iso_date(v, "review_date")

    @model_validator(mode="after")
    def _check_status_invariants(self) -> HumanReviewRecord:
        if self.review_status == "human_verified":
            if not self.reviewer_identity_or_role:
                raise ValueError("human_verified requires non-empty reviewer_identity_or_role")
            if not self.review_date:
                raise ValueError("human_verified requires valid review_date")
            if not self.verification_evidence:
                raise ValueError("human_verified requires non-empty verification_evidence")
            if not self.reviewer_sign_off:
                raise ValueError("human_verified requires explicit reviewer_sign_off=True")
            unresolved = [
                d.discrepancy_id
                for d in self.discrepancy_records
                if d.status != "resolved" or not d.resolved
            ]
            if unresolved:
                raise ValueError(
                    f"Cannot mark human_verified with unresolved discrepancies: {unresolved}"
                )
        elif self.reviewer_sign_off:
            raise ValueError("reviewer_sign_off may only be True when review_status is 'human_verified'")

        if self.review_status == "discrepancy_found" and not self.discrepancy_records:
            raise ValueError("discrepancy_found requires at least one DiscrepancyRecord")
        return self


def validate_review_record(record: HumanReviewRecord) -> HumanReviewRecord:
    """Reconstruct and revalidate a HumanReviewRecord from serialized data (defeats model_copy bypass)."""
    if not isinstance(record, HumanReviewRecord):
        raise TypeError("record must be a HumanReviewRecord instance")
    return HumanReviewRecord.model_validate(record.model_dump(mode="python"))


def transition_review_status(
    record: HumanReviewRecord,
    target_status: ReviewWorkflowStatus,
    *,
    reviewer_identity_or_role: str | None = None,
    review_date: str | None = None,
    verification_notes: str | None = None,
    verification_evidence: str | None = None,
    amendment_or_corrigendum_reference: str | None = None,
    reopen_reason: str | None = None,
    reviewer_sign_off: bool | None = None,
) -> HumanReviewRecord:
    """Validate incoming record, enforce transition matrix & invariants, and return a new validated record."""
    validated_in = validate_review_record(record)
    validated_target = _REVIEW_STATUS_ADAPTER.validate_python(target_status)

    allowed = ALLOWED_STATUS_TRANSITIONS.get(validated_in.review_status, frozenset())
    if validated_target not in allowed:
        raise ValueError(
            f"Disallowed status transition: {validated_in.review_status!r} -> {validated_target!r}"
        )

    next_reviewer = (
        reviewer_identity_or_role
        if reviewer_identity_or_role is not None
        else validated_in.reviewer_identity_or_role
    )
    next_date = review_date if review_date is not None else validated_in.review_date
    next_notes = verification_notes if verification_notes is not None else validated_in.verification_notes
    next_evidence = (
        verification_evidence
        if verification_evidence is not None
        else validated_in.verification_evidence
    )
    next_amendment_ref = (
        amendment_or_corrigendum_reference
        if amendment_or_corrigendum_reference is not None
        else validated_in.amendment_or_corrigendum_reference
    )
    next_reopen_reason = (
        reopen_reason if reopen_reason is not None else validated_in.reopen_reason
    )

    if validated_in.review_status == "rejected" and validated_target == "in_review":
        if not reopen_reason or not reopen_reason.strip():
            raise ValueError("Reopening a rejected record to 'in_review' requires a non-empty reopen_reason")
        if not next_reviewer or not next_reviewer.strip():
            raise ValueError("Reopening a rejected record requires reviewer_identity_or_role")

    if validated_in.review_status == "human_verified" and validated_target != "human_verified":
        # Clear prior verification sign-off and evidence on material review reset
        next_sign_off = False
        if verification_evidence is None:
            next_evidence = None
    else:
        next_sign_off = (
            (validated_in.reviewer_sign_off if reviewer_sign_off is None else reviewer_sign_off)
            if validated_target == "human_verified"
            else False
        )

    payload = validated_in.model_dump(mode="python")
    payload.update(
        {
            "review_status": validated_target,
            "reviewer_identity_or_role": next_reviewer,
            "review_date": next_date,
            "verification_notes": next_notes,
            "verification_evidence": next_evidence,
            "amendment_or_corrigendum_reference": next_amendment_ref,
            "reopen_reason": next_reopen_reason,
            "reviewer_sign_off": next_sign_off,
        }
    )
    return HumanReviewRecord.model_validate(payload)
