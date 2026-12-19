"""Pydantic schemas for the rule-based statutory_resolver module."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

MappingType = Literal["exact_match", "modified", "repealed", "split", "merged"]
VerificationStatus = Literal["human_verified", "pending_review"]


class MappingEntry(BaseModel):
    """Single verified or pending-review forward statutory mapping entry."""

    old_provision_id: str = Field(..., min_length=1)
    new_provision_ids: list[str] = Field(default_factory=list)
    mapping_type: MappingType
    delta_notes: str = ""
    source_reference: str = Field(..., min_length=1)
    verification_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    verification_status: VerificationStatus

    @field_validator("source_reference")
    @classmethod
    def _non_blank_source(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("source_reference must not be blank")
        return v.strip()


class MappingTableFile(BaseModel):
    """Versioned statutory mapping JSON file schema."""

    schema_version: str = Field(..., min_length=1)
    data_version: str = Field(..., min_length=1)
    last_updated: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    entries: dict[str, MappingEntry] = Field(default_factory=dict)


class ResolvedMapping(BaseModel):
    """Resolved forward or reverse statutory mapping result."""

    query_id: str
    matched_id: str
    match_level: Literal["exact", "parent"]
    direction: Literal["forward", "reverse"]
    old_provision_id: str
    new_provision_ids: list[str]
    status: MappingType
    delta_notes: str = ""
    source_reference: str
    verification_date: str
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
    mappings: list[ResolvedMapping] = Field(default_factory=list)
    unverified_ids: list[str] = Field(default_factory=list)
    resolution_statuses: dict[str, str] = Field(default_factory=dict)
    ambiguous_references: list[str] = Field(default_factory=list)
    unexpanded_ranges: list[UnexpandedRange] = Field(default_factory=list)
    transition_notice: str | None = None
    status: Literal["ok", "no_match"]
    data_version: str
