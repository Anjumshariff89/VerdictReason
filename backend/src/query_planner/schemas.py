"""Pydantic schemas for the deterministic P2 query_planner module."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PlannedSubquery(BaseModel):
    """Single planned retrieval query with verified metadata filters."""

    query: str = Field(..., min_length=1)
    angle: str
    filters: dict[str, Any] = Field(default_factory=dict)


class QueryPlan(BaseModel):
    """Bounded deterministic query plan (1 to 3 initial subqueries)."""

    raw_query: str
    is_multi_angle: bool = False
    plan_reason: str = "single_focus"
    subqueries: list[PlannedSubquery] = Field(..., min_length=1, max_length=3)


class PassageProvenance(BaseModel):
    """Provenance of a retrieved passage across planned subqueries."""

    subquery: str
    angle: str
    rank: int
    rrf_score: float = 0.0


class MergedRetrievalResult(BaseModel):
    """Deterministically merged and deduplicated results across subqueries."""

    passages: list[dict[str, Any]] = Field(default_factory=list)
    provenance_by_key: dict[str, list[PassageProvenance]] = Field(default_factory=dict)
    sub_queries_executed: list[str] = Field(default_factory=list)
    retrieval_call_count: int = 0
