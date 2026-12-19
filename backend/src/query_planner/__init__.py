"""Deterministic rule-based multi-angle query planner for VerdictReason /search."""

from src.query_planner.planner import (
    MAX_INITIAL_SUBQUERIES,
    execute_query_plan,
    merge_subquery_results,
    plan_queries,
)
from src.query_planner.schemas import (
    MergedRetrievalResult,
    PassageProvenance,
    PlannedSubquery,
    QueryPlan,
)

__all__ = [
    "MAX_INITIAL_SUBQUERIES",
    "MergedRetrievalResult",
    "PassageProvenance",
    "PlannedSubquery",
    "QueryPlan",
    "execute_query_plan",
    "merge_subquery_results",
    "plan_queries",
]
