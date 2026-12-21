"""Offline human annotation workflow and strict validation for VerdictReason evaluation datasets."""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

AnnotationStatus = Literal[
    "PENDING_HUMAN_ANNOTATION",
    "IN_REVIEW",
    "APPROVED",
    "REJECTED",
    "ADJUDICATION_REQUIRED",
]
ReviewerDecision = Literal["pending", "approved", "rejected", "needs_adjudication"]
DisagreementStatus = Literal["none", "open", "resolved"]
AdjudicationStatus = Literal["not_required", "pending_adjudication", "adjudicated"]
QueryIntent = Literal["pure_judicial", "pure_statutory", "mixed"]

_PLACEHOLDER_VALUES = frozenset(
    {"", "n/a", "na", "none", "null", "placeholder", "tbd", "test", "todo", "unknown", "dummy"}
)


def _is_meaningful_text(value: str | None, *, min_len: int = 2) -> bool:
    if value is None:
        return False
    cleaned = value.strip()
    return len(cleaned) >= min_len and cleaned.lower() not in _PLACEHOLDER_VALUES


def _validate_past_or_today_iso_date(value: str) -> str:
    try:
        parsed = date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError(f"Invalid ISO date: {value!r}") from exc
    if parsed > datetime.now(timezone.utc).date():
        raise ValueError(f"Review date cannot be in the future: {value!r}")
    return parsed.isoformat()


class AnnotationAuditEvent(BaseModel):
    """Tamper-evident append-only audit entry for annotation changes."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    timestamp: str
    actor: str
    action: str
    previous_status: AnnotationStatus
    new_status: AnnotationStatus
    details: str
    prev_hash: str
    event_hash: str


def _compute_event_hash(
    *,
    timestamp: str,
    actor: str,
    action: str,
    previous_status: str,
    new_status: str,
    details: str,
    prev_hash: str,
) -> str:
    payload = json.dumps(
        {
            "timestamp": timestamp,
            "actor": actor,
            "action": action,
            "previous_status": previous_status,
            "new_status": new_status,
            "details": details,
            "prev_hash": prev_hash,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class AnnotationRecord(BaseModel):
    """Validated human-annotation record for a single evaluation query."""

    model_config = ConfigDict(extra="forbid")

    query_id: str
    query: str
    query_intent: QueryIntent
    category: str | None = None
    answerability: str | None = None
    expected_case_ids: list[str] = Field(default_factory=list)
    expected_citations: list[str] = Field(default_factory=list)
    expected_abstention: bool
    statutory_verification_required: bool
    reviewer_decision: ReviewerDecision = "pending"
    reviewer_id: str | None = None
    reviewer_name: str | None = None
    reviewer_qualification: str | None = None
    evidence_references: list[str] = Field(default_factory=list)
    source_references: list[str] = Field(default_factory=list)
    review_date: str | None = None
    disagreement_status: DisagreementStatus = "none"
    adjudication_status: AdjudicationStatus = "not_required"
    annotation_status: AnnotationStatus = "PENDING_HUMAN_ANNOTATION"
    audit_trail: list[AnnotationAuditEvent] = Field(default_factory=list)

    @model_validator(mode="after")
    def _enforce_approval_invariants(self) -> "AnnotationRecord":
        if not _is_meaningful_text(self.query_id, min_len=2):
            raise ValueError("query_id must be a non-empty identifier.")
        if not _is_meaningful_text(self.query, min_len=3):
            raise ValueError("query must be non-empty.")

        if self.review_date is not None:
            self.review_date = _validate_past_or_today_iso_date(self.review_date)

        if self.annotation_status == "APPROVED":
            if self.reviewer_decision != "approved":
                raise ValueError("APPROVED annotation requires reviewer_decision='approved'.")
            if not _is_meaningful_text(self.reviewer_id, min_len=2):
                raise ValueError("APPROVED annotation requires a valid reviewer_id.")
            if not _is_meaningful_text(self.reviewer_name, min_len=2):
                raise ValueError("APPROVED annotation requires a valid reviewer_name.")
            if not _is_meaningful_text(self.reviewer_qualification, min_len=3):
                raise ValueError("APPROVED annotation requires a valid reviewer_qualification.")
            if self.review_date is None:
                raise ValueError("APPROVED annotation requires a valid review_date.")
            has_refs = any(_is_meaningful_text(r, min_len=3) for r in self.evidence_references) or any(
                _is_meaningful_text(r, min_len=3) for r in self.source_references
            )
            if not has_refs:
                raise ValueError("APPROVED annotation requires at least one evidence or source reference.")
            if self.disagreement_status == "open" or self.adjudication_status == "pending_adjudication":
                raise ValueError("APPROVED annotation cannot have open disagreement or pending adjudication.")
            if (
                not self.expected_abstention
                and self.query_intent != "pure_statutory"
                and not (self.expected_case_ids or self.expected_citations)
            ):
                raise ValueError(
                    "Non-abstention judicial/mixed APPROVED annotation requires expected_case_ids or expected_citations."
                )

        if self.disagreement_status == "open" and self.annotation_status == "PENDING_HUMAN_ANNOTATION":
            raise ValueError("Open disagreement cannot remain PENDING_HUMAN_ANNOTATION.")

        return self


def load_annotation_dataset(path: Path) -> list[AnnotationRecord]:
    """Load JSONL evaluation/annotation records strictly."""
    records: list[AnnotationRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        if "human_annotation_status" in raw and "annotation_status" not in raw:
            raw["annotation_status"] = raw.pop("human_annotation_status")
        records.append(AnnotationRecord.model_validate(raw))
    return records


def save_annotation_dataset_atomic(records: list[AnnotationRecord], path: Path) -> None:
    """Atomically write annotation JSONL records without partial writes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(rec.model_dump_json() for rec in records) + ("\n" if records else "")
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def apply_annotation_update(
    existing: AnnotationRecord,
    *,
    expected_case_ids: list[str] | None = None,
    expected_citations: list[str] | None = None,
    expected_abstention: bool | None = None,
    reviewer_decision: ReviewerDecision,
    reviewer_id: str,
    reviewer_name: str,
    reviewer_qualification: str,
    evidence_references: list[str],
    source_references: list[str],
    review_date: str,
    disagreement_status: DisagreementStatus = "none",
    adjudication_status: AdjudicationStatus = "not_required",
    annotation_status: AnnotationStatus,
    details: str = "annotation_update",
) -> AnnotationRecord:
    """Apply a validated human annotation update while preserving query wording and audit history."""
    if not _is_meaningful_text(reviewer_id, min_len=2):
        raise ValueError("reviewer_id is required for annotation updates.")

    ts = datetime.now(timezone.utc).isoformat()
    prev_hash = existing.audit_trail[-1].event_hash if existing.audit_trail else "GENESIS"
    event_hash = _compute_event_hash(
        timestamp=ts,
        actor=reviewer_id.strip(),
        action=f"decision:{reviewer_decision}",
        previous_status=existing.annotation_status,
        new_status=annotation_status,
        details=details,
        prev_hash=prev_hash,
    )
    event = AnnotationAuditEvent(
        timestamp=ts,
        actor=reviewer_id.strip(),
        action=f"decision:{reviewer_decision}",
        previous_status=existing.annotation_status,
        new_status=annotation_status,
        details=details,
        prev_hash=prev_hash,
        event_hash=event_hash,
    )

    updated_data = existing.model_dump()
    updated_data.update(
        {
            "expected_case_ids": (
                list(expected_case_ids) if expected_case_ids is not None else list(existing.expected_case_ids)
            ),
            "expected_citations": (
                list(expected_citations) if expected_citations is not None else list(existing.expected_citations)
            ),
            "expected_abstention": (
                expected_abstention if expected_abstention is not None else existing.expected_abstention
            ),
            "reviewer_decision": reviewer_decision,
            "reviewer_id": reviewer_id.strip(),
            "reviewer_name": reviewer_name.strip(),
            "reviewer_qualification": reviewer_qualification.strip(),
            "evidence_references": list(evidence_references),
            "source_references": list(source_references),
            "review_date": review_date,
            "disagreement_status": disagreement_status,
            "adjudication_status": adjudication_status,
            "annotation_status": annotation_status,
            "audit_trail": [*existing.audit_trail, event],
        }
    )
    return AnnotationRecord.model_validate(updated_data)


def verify_annotation_audit_trail(record: AnnotationRecord) -> bool:
    """Verify hash-chain integrity of an AnnotationRecord's audit_trail."""
    expected_prev = "GENESIS"
    for event in record.audit_trail:
        if event.prev_hash != expected_prev:
            return False
        recomputed = _compute_event_hash(
            timestamp=event.timestamp,
            actor=event.actor,
            action=event.action,
            previous_status=event.previous_status,
            new_status=event.new_status,
            details=event.details,
            prev_hash=event.prev_hash,
        )
        if event.event_hash != recomputed:
            return False
        expected_prev = event.event_hash
    return True
