"""Internal-only audit_log schemas for auditor_gate (never exposed in HTTP responses)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class StrippedSentenceRecord(BaseModel):
    """Metadata-only record of a stripped sentence (no raw text)."""

    group_index: int
    sentence_index: int
    reason_code: str
    sentence_hmac: str | None = None


class RemovedGroupRecord(BaseModel):
    """Record of a theme/reason group removed after cascade cleanup."""

    group_index: int
    label: str


class NoticesEnforcedRecord(BaseModel):
    """Tracks canonical notice enforcement and any LLM-supplied overrides."""

    research_aid_injected: bool = True
    transition_notice_injected: bool = False
    llm_disclaimer_replaced: bool = False
    llm_statutory_notice_replaced: bool = False


class AuditLog(BaseModel):
    """Internal-only audit log emitted to structured server logs."""

    dropped_case_ids: list[str] = Field(default_factory=list)
    removed_groups: list[RemovedGroupRecord] = Field(default_factory=list)
    stripped_sentences: list[StrippedSentenceRecord] = Field(default_factory=list)
    framing_injected: bool = False
    notices_enforced: NoticesEnforcedRecord = Field(default_factory=NoticesEnforcedRecord)
    fallback_used: bool = False
    fallback_reason: str | None = None
