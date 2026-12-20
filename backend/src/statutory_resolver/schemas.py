"""Pydantic schemas for the rule-based statutory_resolver module."""

from __future__ import annotations

from datetime import date
import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

MappingType = Literal["exact_match", "modified", "repealed", "split", "merged", "new"]
VerificationStatus = Literal["pending_review", "human_verified", "rejected"]
ActName = Literal["IPC", "BNS", "CrPC", "BNSS", "IEA", "BSA"]

_LEGACY_TO_CURRENT_ACT: dict[str, str] = {
    "IPC": "BNS",
    "CrPC": "BNSS",
    "IEA": "BSA",
}
_CURRENT_TO_LEGACY_ACT: dict[str, str] = {v: k for k, v in _LEGACY_TO_CURRENT_ACT.items()}
_PROVISION_ID_RE = re.compile(
    r"^(IPC|BNS|CrPC|BNSS|IEA|BSA)_[0-9]+[A-Za-z0-9()\-]*$"
)
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?$")
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _validate_iso_date(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not _ISO_DATE_RE.match(cleaned):
        raise ValueError(f"{field_name} must be a valid ISO 8601 YYYY-MM-DD date")
    try:
        date.fromisoformat(cleaned)
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid ISO 8601 YYYY-MM-DD date") from exc
    return cleaned


class MappingEntry(BaseModel):
    """Single verified, pending-review, or rejected statutory mapping entry."""

    mapping_id: str | None = None
    source_act: ActName | None = None
    source_provision: str | None = None
    target_act: ActName | None = None
    target_provision_ids: list[str] = Field(default_factory=list)

    # Backward-compatible aliases used in v1 fixtures
    old_provision_id: str | None = None
    new_provision_ids: list[str] = Field(default_factory=list)

    mapping_type: MappingType
    notes: str = ""
    delta_notes: str = ""
    source_reference: str = Field(..., min_length=1)
    verification_status: VerificationStatus
    verification_date: str
    verified_by: str | None = None
    effective_date: str | None = None

    @field_validator("source_reference")
    @classmethod
    def _non_blank_source(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("source_reference must not be blank")
        return v.strip()

    @field_validator("verified_by")
    @classmethod
    def _non_blank_verified_by(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if not v.strip():
            raise ValueError("verified_by must not be blank when provided")
        return v.strip()

    @field_validator("mapping_id")
    @classmethod
    def _non_blank_mapping_id(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if not v.strip():
            raise ValueError("mapping_id must not be blank when provided")
        return v.strip()

    @field_validator("verification_date")
    @classmethod
    def _valid_verification_date(cls, v: str) -> str:
        return _validate_iso_date(v, "verification_date")

    @field_validator("effective_date")
    @classmethod
    def _valid_effective_date(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _validate_iso_date(v, "effective_date")

    @model_validator(mode="after")
    def _validate_structure_and_sync_aliases(self) -> "MappingEntry":
        # Sync notes <-> delta_notes (reject conflicting non-empty values)
        notes_clean = self.notes.strip()
        delta_clean = self.delta_notes.strip()
        if notes_clean and delta_clean and notes_clean != delta_clean:
            raise ValueError("notes and delta_notes must match when both are provided")
        if notes_clean and not delta_clean:
            self.delta_notes = self.notes
        elif delta_clean and not notes_clean:
            self.notes = self.delta_notes

        # Sync target_provision_ids <-> new_provision_ids
        targets = self.target_provision_ids or self.new_provision_ids
        if self.target_provision_ids and self.new_provision_ids and self.target_provision_ids != self.new_provision_ids:
            raise ValueError("target_provision_ids and new_provision_ids must match when both are provided")
        self.target_provision_ids = list(targets)
        self.new_provision_ids = list(targets)

        # Validate each target provision identifier
        for tid in self.target_provision_ids:
            if not _PROVISION_ID_RE.match(tid):
                raise ValueError(f"Invalid target provision identifier: {tid!r}")

        # Derive/validate source provision for non-'new' entries
        if self.mapping_type == "new":
            if self.old_provision_id or self.source_provision or self.source_act:
                raise ValueError("'new' mapping_type must not specify a legacy source provision")
            if not self.target_provision_ids:
                raise ValueError("'new' mapping_type requires at least one target_provision_id")
            derived_target_act = self.target_provision_ids[0].split("_", 1)[0]
            if self.target_act is None:
                self.target_act = derived_target_act  # type: ignore[assignment]
            elif self.target_act != derived_target_act:
                raise ValueError("target_act does not match target_provision_ids prefix")
        else:
            if not self.old_provision_id:
                if self.source_act and self.source_provision:
                    prov = self.source_provision.strip()
                    self.old_provision_id = (
                        prov if prov.startswith(f"{self.source_act}_") else f"{self.source_act}_{prov}"
                    )
                else:
                    raise ValueError(f"{self.mapping_type!r} mapping requires old_provision_id or source_act + source_provision")

            if not _PROVISION_ID_RE.match(self.old_provision_id):
                raise ValueError(f"Invalid source provision identifier: {self.old_provision_id!r}")

            old_act, old_sec = self.old_provision_id.split("_", 1)
            if old_act not in _LEGACY_TO_CURRENT_ACT:
                raise ValueError(f"source_act must be a legacy act (IPC, CrPC, IEA), got {old_act!r}")
            if self.source_act is None:
                self.source_act = old_act  # type: ignore[assignment]
            elif self.source_act != old_act:
                raise ValueError("source_act does not match old_provision_id prefix")
            if self.source_provision is None:
                self.source_provision = old_sec

            expected_target_act = _LEGACY_TO_CURRENT_ACT[old_act]
            if self.mapping_type == "repealed":
                if self.target_provision_ids:
                    raise ValueError("'repealed' mapping_type must not have target_provision_ids")
            else:
                if not self.target_provision_ids:
                    raise ValueError(f"{self.mapping_type!r} mapping_type requires at least one target_provision_id")
                if self.mapping_type == "exact_match" and len(self.target_provision_ids) != 1:
                    raise ValueError("'exact_match' mapping_type requires exactly one target_provision_id")
                if self.mapping_type == "split" and len(self.target_provision_ids) < 2:
                    raise ValueError("'split' mapping_type requires at least two target_provision_ids")

                for tid in self.target_provision_ids:
                    t_act = tid.split("_", 1)[0]
                    if t_act != expected_target_act:
                        raise ValueError(
                            f"Incompatible target act {t_act!r} for source act {old_act!r}; expected {expected_target_act!r}"
                        )
                if self.target_act is None:
                    self.target_act = expected_target_act  # type: ignore[assignment]
                elif self.target_act != expected_target_act:
                    raise ValueError(f"target_act {self.target_act!r} incompatible with source_act {old_act!r}")

        return self


class MappingTableFile(BaseModel):
    """Versioned statutory mapping JSON file schema."""

    schema_version: str = Field(..., min_length=1)
    data_version: str = Field(..., min_length=1)
    last_updated: str
    entries: dict[str, MappingEntry] | list[MappingEntry] = Field(default_factory=dict)

    @field_validator("schema_version", "data_version")
    @classmethod
    def _valid_semver(cls, v: str) -> str:
        cleaned = v.strip()
        if not _SEMVER_RE.match(cleaned):
            raise ValueError(f"Invalid semantic version: {v!r}")
        return cleaned

    @field_validator("last_updated")
    @classmethod
    def _valid_last_updated(cls, v: str) -> str:
        return _validate_iso_date(v, "last_updated")

    @model_validator(mode="after")
    def _validate_uniqueness_and_conflicts(self) -> "MappingTableFile":
        items: list[tuple[str, MappingEntry]] = (
            list(self.entries.items())
            if isinstance(self.entries, dict)
            else [(e.mapping_id or f"idx_{i}", e) for i, e in enumerate(self.entries)]
        )

        seen_mapping_ids: set[str] = set()
        verified_sources: dict[str, str] = {}

        for key, entry in items:
            eff_id = entry.mapping_id or key
            if eff_id in seen_mapping_ids:
                raise ValueError(f"Duplicate mapping_id detected: {eff_id!r}")
            seen_mapping_ids.add(eff_id)

            if entry.verification_status == "human_verified" and entry.old_provision_id:
                if entry.old_provision_id in verified_sources:
                    raise ValueError(
                        f"Conflicting human_verified mappings for source provision {entry.old_provision_id!r}"
                    )
                verified_sources[entry.old_provision_id] = eff_id

        return self


class ResolvedMapping(BaseModel):
    """Resolved forward, reverse, or new-provision statutory mapping result."""

    query_id: str
    matched_id: str
    match_level: Literal["exact", "parent"]
    direction: Literal["forward", "reverse", "new"]
    old_provision_id: str | None = None
    new_provision_ids: list[str]
    status: MappingType
    delta_notes: str = ""
    source_reference: str
    verification_date: str
    verified_by: str | None = None
    effective_date: str | None = None
    verification_status: Literal["human_verified"]


class UnexpandedRange(BaseModel):
    """Represents an unexpanded section range such as '302-304 IPC'."""

    raw: str
    act: str
    start: str
    end: str
    note: str = "Range not expanded; only endpoints reported."


class StatutoryResolverResult(BaseModel):
    """Structured JSON-serializable output of statutory_resolver."""

    detected_sections: list[str] = Field(default_factory=list)
    normalized_ids: list[str] = Field(default_factory=list)
    historical_ids: list[str] = Field(default_factory=list)
    current_ids: list[str] = Field(default_factory=list)
    mappings: list[ResolvedMapping] = Field(default_factory=list)
    unverified_ids: list[str] = Field(default_factory=list)
    not_yet_effective_ids: list[str] = Field(default_factory=list)
    resolution_statuses: dict[str, str] = Field(default_factory=dict)
    ambiguous_references: list[str] = Field(default_factory=list)
    unexpanded_ranges: list[UnexpandedRange] = Field(default_factory=list)
    transition_notice: str | None = None
    status: Literal["ok", "no_match"]
    data_version: str
