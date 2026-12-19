"""Pydantic schema for evidence_critic coverage evaluation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class CoverageEvaluation(BaseModel):
    """Explicit, inspectable coverage signals for RRF-merged passages."""

    passage_count: int
    unique_case_count: int
    top_rrf_score: float
    score_spread: float
    query_term_overlap: float
    coverage_status: Literal["sufficient", "weak", "insufficient"]
    reason: str | None = None
