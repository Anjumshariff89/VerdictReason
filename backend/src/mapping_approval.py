"""Independent statutory mapping approval register (Phase 3).

Separates cross-statute mapping approval tracking from BSA entry review
metadata (`BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`) and `BSA-DISC-001`, while
preserving `backend/src/statutory_resolver/data/mappings.v1.json` untouched and
never bypassing `is_passage_verified()`.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

MappingApprovalStatus = Literal["pending_review", "approved", "rejected"]
MappingDecision = Literal["pending", "approved", "rejected", "needs_clarification"]

_PLACEHOLDER_TOKENS = frozenset(
    {
        "",
        "n/a",
        "na",
        "none",
        "null",
        "placeholder",
        "tbd",
        "test",
        "todo",
        "unknown",
        "dummy",
        "fabricated",
        "fake",
        "auto",
    }
)


def _is_valid_non_placeholder(value: str | None, *, min_len: int = 2) -> bool:
    if value is None:
        return False
    cleaned = value.strip()
    if len(cleaned) < min_len:
        return False
    lowered = cleaned.lower()
    if lowered in _PLACEHOLDER_TOKENS:
        return False
    if any(bad in lowered for bad in ("fabricated", "placeholder", "fake_sig")):
        return False
    return True


def _validate_past_or_now_iso_timestamp(value: str) -> str:
    raw = value.strip()
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    try:
        dt = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise ValueError(f"Invalid ISO timestamp: {value!r}") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    if dt > datetime.now(timezone.utc):
        raise ValueError(f"Approval timestamp cannot be in the future: {value!r}")
    return raw


class MappingAuditEvent(BaseModel):
    """Append-only SHA-256 hash-chained audit event for mapping approval changes."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    timestamp: str
    actor: str
    action: str
    previous_status: MappingApprovalStatus
    new_status: MappingApprovalStatus
    details: str
    prev_hash: str
    event_hash: str


def _compute_mapping_event_hash(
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


class MappingApprovalRecord(BaseModel):
    """Validated independent approval record for a single statutory mapping."""

    model_config = ConfigDict(extra="forbid")

    mapping_id: str
    source_provision_id: str
    target_provision_ids: list[str] = Field(min_length=1)
    evidence_references: list[str] = Field(default_factory=list)
    reviewer_id: str | None = None
    reviewer_name: str | None = None
    reviewer_qualification: str | None = None
    signature_reference: str | None = None
    decision: MappingDecision = "pending"
    approval_status: MappingApprovalStatus = "pending_review"
    review_timestamp: str | None = None
    independent_of_bsa_entry_discrepancies: bool = True
    bypasses_statutory_verification: bool = False
    audit_trail: list[MappingAuditEvent] = Field(default_factory=list)

    @model_validator(mode="after")
    def _enforce_mapping_approval_rules(self) -> "MappingApprovalRecord":
        if self.bypasses_statutory_verification:
            raise ValueError("Mapping approval cannot bypass statutory verification.")
        if not _is_valid_non_placeholder(self.mapping_id, min_len=3):
            raise ValueError("mapping_id must be a valid non-empty identifier.")
        if not _is_valid_non_placeholder(self.source_provision_id, min_len=3):
            raise ValueError("source_provision_id must be a valid non-empty identifier.")
        if any(not _is_valid_non_placeholder(t, min_len=3) for t in self.target_provision_ids):
            raise ValueError("All target_provision_ids must be valid non-placeholder identifiers.")

        if self.review_timestamp is not None:
            self.review_timestamp = _validate_past_or_now_iso_timestamp(self.review_timestamp)

        if self.approval_status == "approved":
            if self.decision != "approved":
                raise ValueError("Approved mapping requires decision='approved'.")
            if not _is_valid_non_placeholder(self.reviewer_id, min_len=2):
                raise ValueError("Approved mapping requires a valid non-placeholder reviewer_id.")
            if not _is_valid_non_placeholder(self.reviewer_name, min_len=2):
                raise ValueError("Approved mapping requires a valid non-placeholder reviewer_name.")
            if not _is_valid_non_placeholder(self.reviewer_qualification, min_len=3):
                raise ValueError("Approved mapping requires a valid reviewer_qualification.")
            if not _is_valid_non_placeholder(self.signature_reference, min_len=4):
                raise ValueError("Approved mapping requires a valid signature_reference.")
            if self.review_timestamp is None:
                raise ValueError("Approved mapping requires a valid review_timestamp.")
            if not any(_is_valid_non_placeholder(e, min_len=3) for e in self.evidence_references):
                raise ValueError("Approved mapping requires at least one evidence_reference.")

        return self


class MappingApprovalRegister(BaseModel):
    """Top-level container for independent statutory mapping approval tracking."""

    model_config = ConfigDict(extra="forbid")

    register_version: str = "1.0.0"
    mappings_source_file: str = "backend/src/statutory_resolver/data/mappings.v1.json"
    mappings_source_sha256: str = "1fb13e4c24c047c81c51d2fa62cacf7b201127de7679916fe33aba1c3b5146d9"
    approval_count: int = 0
    production_status: Literal["NOT_PRODUCTION_READY"] = "NOT_PRODUCTION_READY"
    mappings: list[MappingApprovalRecord] = Field(default_factory=list)


def approve_or_update_mapping(
    record: MappingApprovalRecord,
    *,
    decision: MappingDecision,
    approval_status: MappingApprovalStatus,
    reviewer_id: str,
    reviewer_name: str,
    reviewer_qualification: str,
    signature_reference: str,
    evidence_references: list[str],
    review_timestamp: str,
    details: str = "mapping_review_update",
) -> MappingApprovalRecord:
    """Validate and record a mapping review decision with an immutable audit event."""
    if not _is_valid_non_placeholder(reviewer_id, min_len=2):
        raise ValueError("Valid reviewer_id is required for mapping review updates.")

    ts = datetime.now(timezone.utc).isoformat()
    prev_hash = record.audit_trail[-1].event_hash if record.audit_trail else "GENESIS"
    event_hash = _compute_mapping_event_hash(
        timestamp=ts,
        actor=reviewer_id.strip(),
        action=f"decision:{decision}",
        previous_status=record.approval_status,
        new_status=approval_status,
        details=details,
        prev_hash=prev_hash,
    )
    event = MappingAuditEvent(
        timestamp=ts,
        actor=reviewer_id.strip(),
        action=f"decision:{decision}",
        previous_status=record.approval_status,
        new_status=approval_status,
        details=details,
        prev_hash=prev_hash,
        event_hash=event_hash,
    )

    data = record.model_dump()
    data.update(
        {
            "decision": decision,
            "approval_status": approval_status,
            "reviewer_id": reviewer_id.strip(),
            "reviewer_name": reviewer_name.strip(),
            "reviewer_qualification": reviewer_qualification.strip(),
            "signature_reference": signature_reference.strip(),
            "evidence_references": list(evidence_references),
            "review_timestamp": review_timestamp,
            "audit_trail": [*record.audit_trail, event],
        }
    )
    return MappingApprovalRecord.model_validate(data)


def load_mapping_register(path: Path) -> MappingApprovalRegister:
    return MappingApprovalRegister.model_validate(json.loads(path.read_text(encoding="utf-8")))


def save_mapping_register_atomic(register: MappingApprovalRegister, path: Path) -> None:
    register_copy = register.model_copy(
        update={"approval_count": sum(1 for m in register.mappings if m.approval_status == "approved")}
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    content = register_copy.model_dump_json(indent=2) + "\n"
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
