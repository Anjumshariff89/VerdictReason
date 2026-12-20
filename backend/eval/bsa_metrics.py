"""Phase 3C retrieval evaluation metrics for statutory + judicial corpus benchmarks."""

from __future__ import annotations

import math
from typing import Any

REQUIRED_PROVENANCE_FIELDS = (
    "document_id",
    "chunk_id",
    "source_url",
    "source_hash",
    "source_version",
    "verification_status",
)


def recall_at_k(retrieved_ids: list[str], expected_ids: set[str], k: int) -> float:
    if not expected_ids:
        return 0.0
    hits = len(set(retrieved_ids[:k]) & expected_ids)
    return round(hits / len(expected_ids), 4)


def precision_at_k(retrieved_ids: list[str], expected_ids: set[str], k: int) -> float:
    top = retrieved_ids[:k]
    if not top:
        return 0.0
    hits = sum(1 for cid in top if cid in expected_ids)
    return round(hits / len(top), 4)


def reciprocal_rank(retrieved_ids: list[str], expected_ids: set[str]) -> float:
    for idx, cid in enumerate(retrieved_ids, 1):
        if cid in expected_ids:
            return round(1.0 / idx, 4)
    return 0.0


def ndcg_at_k(retrieved_ids: list[str], expected_ids: set[str], k: int) -> float:
    if not expected_ids:
        return 0.0
    dcg = sum(
        1.0 / math.log2(idx + 1)
        for idx, cid in enumerate(retrieved_ids[:k], 1)
        if cid in expected_ids
    )
    ideal_hits = min(len(expected_ids), k)
    idcg = sum(1.0 / math.log2(idx + 1) for idx in range(1, ideal_hits + 1))
    return round(dcg / idcg, 4) if idcg > 0 else 0.0


def provenance_completeness(passages: list[dict[str, Any]]) -> float:
    if not passages:
        return 0.0
    complete = sum(
        1
        for p in passages
        if all(str(p.get(f) or "").strip() for f in REQUIRED_PROVENANCE_FIELDS)
    )
    return round(complete / len(passages), 4)
