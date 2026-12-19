"""Deterministic rule-scored evidence critic and 1-retry query reformulator."""

from __future__ import annotations

import re
from typing import Any

from src.evidence_critic.schemas import CoverageEvaluation
from src.statutory_resolver.schemas import StatutoryResolverResult

_FILLER_WORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "in",
    "on",
    "at",
    "to",
    "for",
    "with",
    "by",
    "from",
    "what",
    "which",
    "who",
    "whom",
    "when",
    "where",
    "why",
    "how",
    "do",
    "does",
    "did",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "have",
    "has",
    "had",
    "can",
    "could",
    "would",
    "should",
    "will",
    "may",
    "might",
    "please",
    "tell",
    "me",
    "about",
    "explain",
    "give",
    "show",
    "find",
    "cases",
    "case",
    "courts",
    "court",
    "judgments",
    "judgment",
    "reasons",
    "reason",
    "factors",
    "consider",
    "considering",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def _extract_meaningful_terms(
    query: str,
    statutory_resolver_result: StatutoryResolverResult | None = None,
) -> list[str]:
    tokens = [t.lower() for t in _TOKEN_RE.findall(query)]
    terms: list[str] = []
    seen: set[str] = set()
    for tok in tokens:
        if len(tok) < 2 or tok in _FILLER_WORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            terms.append(tok)

    if statutory_resolver_result:
        for cid in statutory_resolver_result.normalized_ids:
            if "_" in cid:
                act, sec = cid.split("_", 1)
                for part in (act.lower(), sec.lower()):
                    if part and part not in seen:
                        seen.add(part)
                        terms.append(part)
    return terms


def evaluate_coverage(
    query: str,
    rrf_passages: list[dict[str, Any]],
    statutory_resolver_result: StatutoryResolverResult | None = None,
) -> CoverageEvaluation:
    """Deterministically score RRF passage coverage before synthesis."""
    passage_count = len(rrf_passages)
    unique_ids = {
        str(p.get("case_id", "")).strip()
        for p in rrf_passages
        if str(p.get("case_id", "")).strip()
    }
    unique_case_count = len(unique_ids)

    scores = [float(p.get("rrf_score") or 0.0) for p in rrf_passages]
    top_rrf_score = round(max(scores), 6) if scores else 0.0
    score_spread = round(max(scores) - min(scores), 6) if len(scores) >= 2 else 0.0

    query_terms = _extract_meaningful_terms(query, statutory_resolver_result)
    if query_terms and rrf_passages:
        corpus_blob = " ".join(
            " ".join(
                str(p.get(field, "") or "")
                for field in (
                    "case_title",
                    "crime_type",
                    "bail_type",
                    "bail_outcome",
                    "ipc_sections",
                    "bns_mapped_sections",
                    "bnss_mapped_sections",
                    "special_laws",
                    "chunk_text",
                )
            )
            for p in rrf_passages
        ).lower()
        hits = sum(1 for term in query_terms if re.search(rf"\b{re.escape(term)}\b", corpus_blob))
        query_term_overlap = round(hits / len(query_terms), 4)
    else:
        query_term_overlap = 0.0

    if passage_count == 0 or unique_case_count == 0:
        return CoverageEvaluation(
            passage_count=passage_count,
            unique_case_count=unique_case_count,
            top_rrf_score=top_rrf_score,
            score_spread=score_spread,
            query_term_overlap=query_term_overlap,
            coverage_status="insufficient",
            reason="no_passages_retrieved",
        )

    if unique_case_count == 1 and top_rrf_score < 0.015 and query_term_overlap < 0.25:
        return CoverageEvaluation(
            passage_count=passage_count,
            unique_case_count=unique_case_count,
            top_rrf_score=top_rrf_score,
            score_spread=score_spread,
            query_term_overlap=query_term_overlap,
            coverage_status="insufficient",
            reason="single_low_relevance_passage",
        )

    if query_term_overlap == 0.0 and top_rrf_score < 0.015:
        return CoverageEvaluation(
            passage_count=passage_count,
            unique_case_count=unique_case_count,
            top_rrf_score=top_rrf_score,
            score_spread=score_spread,
            query_term_overlap=query_term_overlap,
            coverage_status="insufficient",
            reason="zero_lexical_and_low_rrf_score",
        )

    if unique_case_count >= 2 and (top_rrf_score >= 0.02 or query_term_overlap >= 0.35):
        return CoverageEvaluation(
            passage_count=passage_count,
            unique_case_count=unique_case_count,
            top_rrf_score=top_rrf_score,
            score_spread=score_spread,
            query_term_overlap=query_term_overlap,
            coverage_status="sufficient",
            reason=None,
        )

    if unique_case_count >= 3 and query_term_overlap >= 0.2:
        return CoverageEvaluation(
            passage_count=passage_count,
            unique_case_count=unique_case_count,
            top_rrf_score=top_rrf_score,
            score_spread=score_spread,
            query_term_overlap=query_term_overlap,
            coverage_status="sufficient",
            reason=None,
        )

    return CoverageEvaluation(
        passage_count=passage_count,
        unique_case_count=unique_case_count,
        top_rrf_score=top_rrf_score,
        score_spread=score_spread,
        query_term_overlap=query_term_overlap,
        coverage_status="weak",
        reason="weak_rrf_coverage",
    )


def reformulate_query(
    query: str,
    statutory_resolver_result: StatutoryResolverResult | None = None,
) -> str:
    """Deterministically build a single secondary query without mutating the original."""
    core_tokens = [
        tok
        for tok in _TOKEN_RE.findall(query)
        if len(tok) >= 2 and tok.lower() not in _FILLER_WORDS
    ]
    seen_lower = {t.lower() for t in core_tokens}

    if statutory_resolver_result:
        for sec in statutory_resolver_result.detected_sections:
            for part in _TOKEN_RE.findall(sec):
                if part.lower() not in seen_lower:
                    seen_lower.add(part.lower())
                    core_tokens.append(part)

    if "bail" not in seen_lower:
        core_tokens.append("bail")

    reformulated = " ".join(core_tokens).strip()
    if not reformulated or reformulated.lower() == query.strip().lower():
        return f"bail judicial reasoning {query.strip()}".strip()
    return reformulated


def merge_passages(
    primary: list[dict[str, Any]],
    secondary: list[dict[str, Any]],
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Merge and deduplicate RRF passages by case_id (preserving highest RRF score)."""
    by_key: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for item in [*primary, *secondary]:
        cid = str(item.get("case_id", "")).strip()
        key = cid or str(item.get("chunk_text", ""))[:80]
        if not key:
            continue
        if key not in by_key:
            by_key[key] = item
            order.append(key)
        else:
            existing_score = float(by_key[key].get("rrf_score") or 0.0)
            new_score = float(item.get("rrf_score") or 0.0)
            if new_score > existing_score:
                by_key[key] = item

    merged = [by_key[k] for k in order]
    merged.sort(key=lambda r: float(r.get("rrf_score") or 0.0), reverse=True)
    return merged[:limit]
