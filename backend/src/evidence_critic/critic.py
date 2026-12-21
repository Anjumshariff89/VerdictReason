"""Deterministic rule-scored evidence critic and 1-retry query reformulator."""

from __future__ import annotations

import re
from typing import Any

from src.evidence_classifier import EVIDENCE_TOPIC_PATTERNS, classify_evidence_query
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
_STATUTORY_SOURCE_TYPES = {"bsa_statutory_text", "historical_iea_statutory_text"}
_UNVERIFIED_STATUSES = {
    "pending_review",
    "in_review",
    "discrepancy_found",
    "awaiting_legal_confirmation",
    "rejected",
}


def classify_passage_source_type(passage: dict[str, Any]) -> str:
    """Distinguish statutory text, historical IEA text, judicial decisions, and commentary."""
    doc_type = str(passage.get("document_type") or "").strip()
    if doc_type in {
        "bsa_statutory_text",
        "historical_iea_statutory_text",
        "judicial_decision",
        "secondary_legal_commentary",
    }:
        return doc_type
    return "judicial_decision"


def is_passage_verified(passage: dict[str, Any]) -> bool:
    """Fail-closed verification gate: unverified statutory passages never count as authority."""
    if not isinstance(passage, dict):
        return False
    source_type = classify_passage_source_type(passage)
    status = str(passage.get("verification_status") or "").strip().lower()

    if source_type in _STATUTORY_SOURCE_TYPES:
        if status != "human_verified":
            return False
        if passage.get("reviewer_sign_off") is not True:
            return False
        if passage.get("unresolved_discrepancies"):
            return False
        disc_id = passage.get("discrepancy_id")
        if disc_id is not None and str(disc_id).strip():
            if passage.get("resolved") is not True:
                return False
            disc_status = passage.get("discrepancy_status")
            if disc_status is not None and str(disc_status).strip().lower() != "resolved":
                return False
        for disc in passage.get("discrepancy_records") or []:
            if not isinstance(disc, dict) or disc.get("resolved") is not True or disc.get("status") != "resolved":
                return False
        return True

    if status in _UNVERIFIED_STATUSES:
        return False
    return True


def filter_verified_statutory_results(passages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop unverified statutory passages while preserving non-statutory judicial retrieval."""
    filtered: list[dict[str, Any]] = []
    for p in passages:
        if classify_passage_source_type(p) in _STATUTORY_SOURCE_TYPES and not is_passage_verified(p):
            continue
        filtered.append(p)
    return filtered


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


_EXPLICIT_65B_RE = re.compile(r"\b(?:section\s+65\s*-?\s*b|65\s*-?\s*b)\b", re.IGNORECASE)


def classify_query_intent_mode(
    query: str,
    statutory_resolver_result: StatutoryResolverResult | None = None,
) -> str:
    """Classify query as 'pure_judicial', 'pure_statutory', or 'mixed'."""
    ev_class = classify_evidence_query(query, statutory_resolver_result)
    has_stat_ref = bool(
        (statutory_resolver_result and any(cid.startswith(("BSA_", "IEA_")) for cid in statutory_resolver_result.normalized_ids))
        or ev_class.has_bsa_reference
        or ev_class.has_historical_iea
        or _EXPLICIT_65B_RE.search(query or "")
    )
    if not has_stat_ref:
        return "pure_judicial"
    asks_case_law = bool(re.search(r"\b(courts?|judgments?|orders?|bail|cases?)\b", query, re.I))
    return "mixed" if asks_case_law else "pure_statutory"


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

    verified_passages = [p for p in rrf_passages if is_passage_verified(p)]
    if not verified_passages:
        return CoverageEvaluation(
            passage_count=passage_count,
            unique_case_count=unique_case_count,
            top_rrf_score=top_rrf_score,
            score_spread=score_spread,
            query_term_overlap=query_term_overlap,
            coverage_status="insufficient",
            reason="unverified_passages_only",
        )

    source_types = [classify_passage_source_type(p) for p in verified_passages]
    has_statutory_support = any(st in _STATUTORY_SOURCE_TYPES for st in source_types)
    has_judicial_support = any(st == "judicial_decision" for st in source_types)

    if statutory_resolver_result and any(
        cid.startswith(("BSA_", "IEA_")) for cid in statutory_resolver_result.normalized_ids
    ):
        asks_case_law = bool(re.search(r"\b(courts?|judgments?|orders?|bail|cases?)\b", query, re.I))
        if not asks_case_law and not has_statutory_support:
            return CoverageEvaluation(
                passage_count=passage_count,
                unique_case_count=unique_case_count,
                top_rrf_score=top_rrf_score,
                score_spread=score_spread,
                query_term_overlap=query_term_overlap,
                coverage_status="insufficient" if top_rrf_score < 0.015 else "weak",
                reason="missing_verified_statutory_support",
            )
        if asks_case_law and has_statutory_support and not has_judicial_support:
            return CoverageEvaluation(
                passage_count=passage_count,
                unique_case_count=unique_case_count,
                top_rrf_score=top_rrf_score,
                score_spread=score_spread,
                query_term_overlap=query_term_overlap,
                coverage_status="weak",
                reason="missing_judicial_case_support",
            )

    ev_class = classify_evidence_query(query, statutory_resolver_result)
    if ev_class.is_evidence_query and ev_class.evidence_topics:
        topic_pat_map = {name: pat for name, pat, _ in EVIDENCE_TOPIC_PATTERNS}
        covered_topics = sum(
            1
            for topic_name in ev_class.evidence_topics
            if topic_name in topic_pat_map and topic_pat_map[topic_name].search(corpus_blob)
        )
        if covered_topics == 0:
            if top_rrf_score < 0.015:
                return CoverageEvaluation(
                    passage_count=passage_count,
                    unique_case_count=unique_case_count,
                    top_rrf_score=top_rrf_score,
                    score_spread=score_spread,
                    query_term_overlap=query_term_overlap,
                    coverage_status="insufficient",
                    reason="missing_evidence_topic_support",
                )
            return CoverageEvaluation(
                passage_count=passage_count,
                unique_case_count=unique_case_count,
                top_rrf_score=top_rrf_score,
                score_spread=score_spread,
                query_term_overlap=query_term_overlap,
                coverage_status="weak",
                reason="weak_evidence_topic_coverage",
            )
        if len(ev_class.evidence_topics) >= 2 and covered_topics < 2 and top_rrf_score < 0.03:
            return CoverageEvaluation(
                passage_count=passage_count,
                unique_case_count=unique_case_count,
                top_rrf_score=top_rrf_score,
                score_spread=score_spread,
                query_term_overlap=query_term_overlap,
                coverage_status="weak",
                reason="partial_multi_issue_evidence_coverage",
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

    ev_class = classify_evidence_query(query, statutory_resolver_result)
    if ev_class.is_evidence_query:
        for phrase in ev_class.retrieval_focus_terms[:2]:
            for part in _TOKEN_RE.findall(phrase):
                if part.lower() not in seen_lower:
                    seen_lower.add(part.lower())
                    core_tokens.append(part)
    elif "bail" not in seen_lower:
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
