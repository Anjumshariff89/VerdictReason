"""Pydantic v2 request and response schemas for VerdictReason API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class RetrievalFilters(BaseModel):
    crime_type: str | None = None
    bail_outcome: str | None = None
    bail_type: str | None = None
    court: str | None = None
    bail_cancellation_case: bool | None = None


class RetrieveRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    filters: RetrievalFilters | None = None
    k: int = Field(default=8, ge=1, le=8)


class RetrievedCase(BaseModel):
    case_id: str
    chunk_id: str | None = None
    case_title: str
    court: str = "Unknown"
    region: str = "Unknown"
    date: str = "Unknown"
    crime_type: str = "Unknown"
    bail_type: str = "Unknown"
    bail_outcome: str = "Unknown"
    bail_cancellation_case: bool = False
    ipc_sections: str = "Unknown"
    bns_mapped_sections: str = "Unknown"
    bnss_mapped_sections: str = "Unknown"
    special_laws: str = "Unknown"
    prior_cases: str = "Unknown"
    chunk_text: str
    rrf_score: float = 0.0
    document_type: str | None = None
    source_url: str | None = None
    source_authority: str | None = None
    page_start: int | None = None
    page_end: int | None = None
    source_hash: str | None = None
    source_doc_hash: str | None = None
    verification_status: str | None = None


class RetrieveResponse(BaseModel):
    status: str
    query: str
    active_filters: dict[str, Any] = Field(default_factory=dict)
    count: int = 0
    results: list[RetrievedCase] = Field(default_factory=list)
    no_match_message: str | None = None
    suggested_relaxations: list[str] = Field(default_factory=list)


class AnalyzeRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    filters: RetrievalFilters | None = None
    k: int = Field(default=6, ge=1, le=8)


class TraceStage(BaseModel):
    """Single stage status in the /api/analyze execution pipeline."""

    id: str
    label: str
    status: Literal["completed", "running", "failed", "skipped", "pending"]
    detail: str | None = None


class RetrievalTraceInfo(BaseModel):
    """Safe retrieval metrics surfaced to AgentTracePanel."""

    total_passages: int | None = None
    unique_cases: int | None = None
    semantic_status: str | None = None
    keyword_status: str | None = None
    filters_applied: dict[str, Any] = Field(default_factory=dict)
    retry_attempted: bool = False
    deduplicated_passages: int | None = None


class EvidenceTraceInfo(BaseModel):
    """Evidence Critic evaluation details surfaced to AgentTracePanel."""

    status: Literal["sufficient", "weak", "insufficient"] = "sufficient"
    explanation: str | None = None
    retry_attempted: bool = False
    proceeded_to_generation: bool = False
    abstained: bool = False


class CitationAuditTraceInfo(BaseModel):
    """Auditor Gate reference-matching summary surfaced to AgentTracePanel."""

    references_checked: int | None = None
    references_matched: int | None = None
    unsupported_removed: int | None = None
    audit_status: str | None = None
    failure_explanation: str | None = None


class AgentTrace(BaseModel):
    """Lightweight reviewer-friendly execution summary for /search."""

    sub_queries_executed: list[str] = Field(default_factory=list)
    retry_fired: bool = False
    retry_reason: str | None = None
    coverage_status: Literal["sufficient", "weak", "insufficient"] = "sufficient"
    retrieved_case_count: int = 0
    verified_citation_count: int = 0
    guardrail_status: Literal["passed", "redacted", "fallback", "abstained"] = "passed"
    stages: list[TraceStage] | None = None
    retrieval_info: RetrievalTraceInfo | None = None
    evidence_info: EvidenceTraceInfo | None = None
    citation_audit: CitationAuditTraceInfo | None = None
    user_message: str | None = None


class AnalyzeResponse(BaseModel):
    status: str
    query: str
    block_reason: str | None = None
    thematic_summary: str | None = None
    cited_cases: list[str] = Field(default_factory=list)
    statutory_notice: str | None = None
    retrieved_cases: list[RetrievedCase] = Field(default_factory=list)
    active_filters: dict[str, Any] = Field(default_factory=dict)
    no_match_message: str | None = None
    suggested_relaxations: list[str] = Field(default_factory=list)
    fallback_reason: str | None = None
    guardrail_audit: dict[str, Any] | None = None
    disclaimer: str | None = None
    agent_trace: AgentTrace | None = None
