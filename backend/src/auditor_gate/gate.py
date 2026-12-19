"""Synchronous post-generation auditor_gate with fixed 8-step validation pipeline."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from typing import Any

from pydantic import ValidationError

from src.auditor_gate.schemas import (
    AuditLog,
    NoticesEnforcedRecord,
    RemovedGroupRecord,
    StrippedSentenceRecord,
)
from src.auditor_gate.sentence_splitter import split_legal_sentences
from src.constants import RESEARCH_AID_NOTICE
from src.schemas import AnalyzeResponse, RetrievedCase
from src.statutory_resolver.schemas import StatutoryResolverResult

SAFE_FALLBACK_SUMMARY = (
    "Based on the cases retrieved, a reliable thematic summary could not be "
    "generated from the retrieved cases. Please inspect the retrieved case "
    "records directly or refine your search."
)

_FRAMING_ANCHOR_RE = re.compile(
    r"^\s*Based on the (?:cases retrieved|retrieved cases)\b",
    re.IGNORECASE,
)

# Counts explicitly scoped to the retrieved set (must be preserved)
_RETRIEVED_SCOPED_RE = re.compile(
    r"\b(?:\d+\s+(?:of|out\s+of)\s+(?:the\s+)?\d+\s+(?:retrieved\s+)?cases?|in\s+the\s+cases\s+retrieved|among\s+(?:the\s+)?retrieved\s+cases)\b",
    re.IGNORECASE,
)

# Quoted statutory/sentence terms like "one-third of the sentence"
_QUOTED_TERM_RE = re.compile(
    r"\b(?:one|two|half|a)\s*[-\s]?(?:third|half|quarter)s?\s+of\s+the\s+(?:sentence|maximum\s+period)\b",
    re.IGNORECASE,
)

# Disallowed general statistics / proportions
_UNSUPPORTED_STATISTIC_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*%|\b(?:win|success|grant|rejection|conviction)\s+rate\b|"
    r"\b(?:most|majority\s+of)\s+(?:judges|courts|benches|cases)\b|"
    r"\bstatistically\s+(?:likely|probable|certain)\b)",
    re.IGNORECASE,
)

# Unqualified universal claims (when not grounded by a citation in the sentence/group)
_ABSOLUTE_RULE_RE = re.compile(
    r"\b(?:bail\s+is\s+(?:always|never)\s+(?:granted|rejected|denied)|"
    r"courts\s+(?:must\s+)?(?:always|never)\s+(?:grant|reject|deny)|"
    r"guaranteed\s+(?:to\s+get\s+)?bail)\b",
    re.IGNORECASE,
)

# Judge-specific bias / tendency predictions
_JUDGE_BIAS_RE = re.compile(
    r"(?:\b(?:justice|judge)\s+[A-Z][A-Za-z.\s]{1,40}\s+(?:tends\s+to|usually|always|never|is\s+(?:lenient|strict|biased|harsh|favorable))\b|"
    r"\bthis\s+(?:bench|judge|court)\s+is\s+(?:lenient|strict|biased|favorable)\b)",
    re.IGNORECASE,
)

# Free-text case ID patterns (e.g. case_abc123, CASE-123) and [Case Title, Court, Date]
_FREE_TEXT_CASE_ID_RE = re.compile(r"\b(?:case_[A-Za-z0-9_-]+|CASE-\d+)\b")
_BRACKET_CITATION_RE = re.compile(r"\[([^\[\]]+?),\s*[^\[\]]+?,\s*[^\[\]]+?\]")
_DANGLING_STARTER_RE = re.compile(
    r"^(?:This\s+(?:approach|trend|tendency|pattern|view|practice)|"
    r"Such\s+(?:reasoning|tendencies|rulings|orders)|"
    r"These\s+(?:findings|tendencies|patterns)|"
    r"It\s+also)\b",
    re.IGNORECASE,
)


def _hmac_sentence(sentence: str) -> str | None:
    secret = os.getenv("AUDIT_HMAC_SECRET", "").strip()
    if not secret:
        return None
    return hmac.new(secret.encode("utf-8"), sentence.encode("utf-8"), hashlib.sha256).hexdigest()


def _extract_transition_notice(
    statutory_resolver_result: StatutoryResolverResult | dict[str, Any] | None,
) -> str | None:
    if statutory_resolver_result is None:
        return None
    if isinstance(statutory_resolver_result, dict):
        val = statutory_resolver_result.get("transition_notice")
        return str(val) if val else None
    return statutory_resolver_result.transition_notice


def build_safe_fallback(
    query: str = "",
    retrieved_cases: list[RetrievedCase] | None = None,
    statutory_resolver_result: StatutoryResolverResult | dict[str, Any] | None = None,
    fallback_reason: str = "SAFE_FALLBACK",
    audit_log: AuditLog | None = None,
) -> tuple[AnalyzeResponse, AuditLog]:
    """Build a schema-valid fail-closed fallback response with canonical notices."""
    transition_notice = _extract_transition_notice(statutory_resolver_result)
    log = audit_log or AuditLog()
    log.fallback_used = True
    log.fallback_reason = fallback_reason
    log.notices_enforced.research_aid_injected = True
    log.notices_enforced.transition_notice_injected = transition_notice is not None

    resp = AnalyzeResponse(
        status="fallback",
        query=query,
        thematic_summary=SAFE_FALLBACK_SUMMARY,
        cited_cases=[],
        statutory_notice=transition_notice,
        retrieved_cases=retrieved_cases or [],
        fallback_reason=fallback_reason,
        disclaimer=RESEARCH_AID_NOTICE,
    )
    return resp, log


def _has_case_grounding(text: str, retrieved_titles: set[str], retrieved_ids: set[str]) -> bool:
    for m in _BRACKET_CITATION_RE.finditer(text):
        title = m.group(1).strip()
        if title in retrieved_titles:
            return True
    for cid in _FREE_TEXT_CASE_ID_RE.findall(text):
        if cid in retrieved_ids:
            return True
    return False


def _sentence_disallowed_reason(
    sentence: str,
    retrieved_case_ids: set[str],
    retrieved_titles: set[str],
    group_has_grounding: bool,
) -> str | None:
    # 3. Free-text citation check
    for cid in _FREE_TEXT_CASE_ID_RE.findall(sentence):
        if cid not in retrieved_case_ids:
            return "UNGROUNDED_CASE_REFERENCE"
    for m in _BRACKET_CITATION_RE.finditer(sentence):
        title = m.group(1).strip()
        if title not in retrieved_titles and title not in retrieved_case_ids:
            return "UNGROUNDED_CASE_REFERENCE"

    # 4. Disallowed-content contextual checks
    if _JUDGE_BIAS_RE.search(sentence):
        return "JUDGE_BIAS"

    if _UNSUPPORTED_STATISTIC_RE.search(sentence):
        if not (_RETRIEVED_SCOPED_RE.search(sentence) or _QUOTED_TERM_RE.search(sentence)):
            return "UNSUPPORTED_STATISTIC"

    if _ABSOLUTE_RULE_RE.search(sentence):
        sentence_grounded = _has_case_grounding(sentence, retrieved_titles, retrieved_case_ids)
        if not (sentence_grounded or group_has_grounding):
            return "ABSOLUTE_RULE"

    return None


def audit(
    llm_output_json: str | dict[str, Any] | AnalyzeResponse,
    retrieved_case_ids: set[str],
    statutory_resolver_result: StatutoryResolverResult | dict[str, Any] | None = None,
) -> tuple[AnalyzeResponse, AuditLog]:
    """Synchronously audit, filter, and re-validate LLM output before returning from /search."""
    audit_log = AuditLog()
    try:
        # Step 1: Parse + strict schema validation
        if isinstance(llm_output_json, AnalyzeResponse):
            parsed = llm_output_json.model_copy(deep=True)
        elif isinstance(llm_output_json, str):
            raw_obj = json.loads(llm_output_json)
            parsed = AnalyzeResponse.model_validate(raw_obj)
        elif isinstance(llm_output_json, dict):
            parsed = AnalyzeResponse.model_validate(llm_output_json)
        else:
            return build_safe_fallback(
                statutory_resolver_result=statutory_resolver_result,
                fallback_reason="SCHEMA_VALIDATION_FAILED",
                audit_log=audit_log,
            )
    except (json.JSONDecodeError, ValidationError, TypeError, ValueError):
        return build_safe_fallback(
            statutory_resolver_result=statutory_resolver_result,
            fallback_reason="SCHEMA_VALIDATION_FAILED",
            audit_log=audit_log,
        )

    try:
        # Step 2: Structured citation & case_id filtering (exact string membership)
        valid_cases: list[RetrievedCase] = []
        dropped_ids: list[str] = []
        seen_dropped: set[str] = set()

        for case in parsed.retrieved_cases:
            if case.case_id in retrieved_case_ids:
                valid_cases.append(case)
            else:
                if case.case_id not in seen_dropped:
                    seen_dropped.add(case.case_id)
                    dropped_ids.append(case.case_id)

        retrieved_titles: set[str] = {c.case_title for c in valid_cases if c.case_title}
        allowed_cited = retrieved_titles | retrieved_case_ids

        valid_cited: list[str] = []
        for cited in parsed.cited_cases:
            if cited in allowed_cited:
                if cited not in valid_cited:
                    valid_cited.append(cited)
            else:
                if cited not in seen_dropped:
                    seen_dropped.add(cited)
                    dropped_ids.append(cited)

        audit_log.dropped_case_ids = dropped_ids
        parsed.retrieved_cases = valid_cases
        parsed.cited_cases = valid_cited

        # Populate backwards-compatible guardrail_audit summary (never expose removed IDs or internal audit_log)
        parsed.guardrail_audit = {
            "removed_citations": [f"REDACTED_{i + 1}" for i in range(len(dropped_ids))],
            "statistical_sanitized": any(
                s.reason_code == "UNSUPPORTED_STATISTIC" for s in audit_log.stripped_sentences
            ),
            "judge_commentary_suppressed": any(
                s.reason_code == "JUDGE_BIAS" for s in audit_log.stripped_sentences
            ),
        }

        # Steps 3, 4, 5: Free-text citation check, disallowed stripping, cascade cleanup
        dedup_stripped: set[tuple[int, int, str]] = set()
        raw_summary = (parsed.thematic_summary or "").strip()

        if parsed.status == "ok" and raw_summary:
            lines = raw_summary.splitlines()
            groups: list[tuple[str | None, list[str]]] = []
            current_heading: str | None = None
            current_lines: list[str] = []

            for line in lines:
                stripped_line = line.strip()
                if not stripped_line:
                    continue
                if stripped_line.startswith("###") or stripped_line.startswith("##"):
                    if current_heading is not None or current_lines:
                        groups.append((current_heading, current_lines))
                    current_heading = stripped_line
                    current_lines = []
                else:
                    current_lines.append(stripped_line)

            if current_heading is not None or current_lines:
                groups.append((current_heading, current_lines))

            rebuilt_sections: list[str] = []
            for group_idx, (heading, group_lines) in enumerate(groups):
                kept_lines: list[str] = []
                group_text = " ".join(group_lines)
                group_grounded = _has_case_grounding(
                    group_text, retrieved_titles, retrieved_case_ids
                )

                for line in group_lines:
                    bullet_prefix = ""
                    body = line
                    bullet_match = re.match(r"^([\*\-•]\s+)(.+)$", line)
                    if bullet_match:
                        bullet_prefix = bullet_match.group(1)
                        body = bullet_match.group(2)

                    sentences = split_legal_sentences(body)
                    kept_sentences: list[str] = []
                    prior_stripped = False

                    for sent_idx, sentence in enumerate(sentences):
                        reason = _sentence_disallowed_reason(
                            sentence,
                            retrieved_case_ids=retrieved_case_ids,
                            retrieved_titles=retrieved_titles,
                            group_has_grounding=group_grounded,
                        )
                        if reason is None and prior_stripped and _DANGLING_STARTER_RE.search(sentence):
                            reason = "DANGLING_REFERENCE"

                        if reason is not None:
                            prior_stripped = True
                            dedup_key = (group_idx, sent_idx, reason)
                            if dedup_key not in dedup_stripped:
                                dedup_stripped.add(dedup_key)
                                audit_log.stripped_sentences.append(
                                    StrippedSentenceRecord(
                                        group_index=group_idx,
                                        sentence_index=sent_idx,
                                        reason_code=reason,
                                        sentence_hmac=_hmac_sentence(sentence),
                                    )
                                )
                        else:
                            prior_stripped = False
                            kept_sentences.append(sentence)

                    if kept_sentences:
                        kept_lines.append(f"{bullet_prefix}{' '.join(kept_sentences)}")

                if heading is not None and not kept_lines:
                    audit_log.removed_groups.append(
                        RemovedGroupRecord(group_index=group_idx, label=heading)
                    )
                elif kept_lines:
                    if heading is not None:
                        rebuilt_sections.append(heading)
                    rebuilt_sections.extend(kept_lines)

            sanitized_summary = "\n".join(rebuilt_sections).strip()
            if not sanitized_summary:
                return build_safe_fallback(
                    query=parsed.query,
                    retrieved_cases=valid_cases,
                    statutory_resolver_result=statutory_resolver_result,
                    fallback_reason="EMPTY_AFTER_SANITIZATION",
                    audit_log=audit_log,
                )

            # Step 6: Framing enforcement AFTER stripping
            if not _FRAMING_ANCHOR_RE.search(sanitized_summary):
                if sanitized_summary.startswith("###") or sanitized_summary.startswith("##"):
                    sanitized_summary = (
                        "Based on the cases retrieved, the judicial reasoning patterns "
                        "observed are summarised below.\n\n" + sanitized_summary
                    )
                else:
                    sanitized_summary = f"Based on the cases retrieved, {sanitized_summary[0].lower()}{sanitized_summary[1:]}"
                audit_log.framing_injected = True

            parsed.thematic_summary = sanitized_summary

        elif parsed.status == "abstained":
            parsed.thematic_summary = None
            parsed.cited_cases = []
            if not parsed.no_match_message:
                parsed.no_match_message = (
                    "Insufficient retrieved cases to synthesise grounded judicial reasoning."
                )

        elif parsed.status == "fallback":
            audit_log.fallback_used = True
            audit_log.fallback_reason = parsed.fallback_reason or "GEMINI_UNAVAILABLE"
            if not parsed.thematic_summary:
                parsed.thematic_summary = SAFE_FALLBACK_SUMMARY

        # Step 7: Mandatory notice enforcement (by replacement, never trusting LLM output)
        transition_notice = _extract_transition_notice(statutory_resolver_result)
        llm_disclaimer = (parsed.disclaimer or "").strip()
        llm_statutory = (parsed.statutory_notice or "").strip()

        audit_log.notices_enforced = NoticesEnforcedRecord(
            research_aid_injected=True,
            transition_notice_injected=transition_notice is not None,
            llm_disclaimer_replaced=bool(llm_disclaimer and llm_disclaimer != RESEARCH_AID_NOTICE),
            llm_statutory_notice_replaced=bool(
                llm_statutory and llm_statutory != (transition_notice or "")
            ),
        )

        parsed.disclaimer = RESEARCH_AID_NOTICE
        parsed.statutory_notice = transition_notice

        # Step 8: Final Pydantic schema re-validation
        validated = AnalyzeResponse.model_validate(parsed.model_dump())
        return validated, audit_log

    except Exception:
        return build_safe_fallback(
            query=parsed.query if isinstance(parsed, AnalyzeResponse) else "",
            retrieved_cases=parsed.retrieved_cases if isinstance(parsed, AnalyzeResponse) else [],
            statutory_resolver_result=statutory_resolver_result,
            fallback_reason="AUDITOR_INTERNAL_ERROR",
            audit_log=audit_log,
        )
