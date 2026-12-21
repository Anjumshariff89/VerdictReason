"""Centralized AgentTrace sanitization and sensitive-data redaction."""

from __future__ import annotations

from copy import deepcopy
import re
from typing import Any

from src.schemas import AgentTrace

REDACTED_VALUE = "[REDACTED]"

# Safe operational keys that must never be redacted when holding legitimate IDs/hashes/metrics
_ALLOWLISTED_KEYS = {
    "case_id",
    "chunk_id",
    "removed_citations",
    "event_type",
    "timestamp",
    "timestamps",
    "sub_queries_executed",
    "retry_fired",
    "retry_reason",
    "coverage_status",
    "retrieved_case_count",
    "verified_citation_count",
    "guardrail_status",
    "sha256",
    "source_hash",
    "query_hmac",
    "sentence_hmac",
    "dropped_case_ids",
    "fallback_reason",
    "reason_code",
    "label",
    "group_index",
    "sentence_index",
    "stages",
    "id",
    "detail",
    "retrieval_info",
    "total_passages",
    "unique_cases",
    "semantic_status",
    "keyword_status",
    "filters_applied",
    "retry_attempted",
    "deduplicated_passages",
    "evidence_info",
    "status",
    "explanation",
    "proceeded_to_generation",
    "abstained",
    "citation_audit",
    "references_checked",
    "references_matched",
    "unsupported_removed",
    "audit_status",
    "failure_explanation",
    "user_message",
}

_SENSITIVE_KEY_TOKENS = (
    "token",
    "bearer",
    "api_key",
    "apikey",
    "password",
    "passwd",
    "secret",
    "credential",
    "authorization",
    "auth_header",
    "cookie",
    "sql",
    "rpc_param",
    "traceback",
    "stack",
    "exception",
    "raw_error",
    "service_role",
)

_SENSITIVE_KEY_EXACT = {"params", "headers"}

# Patterns scrubbed from free-text strings (while preserving SHA-256 hex & safe IDs)
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{8,}", re.IGNORECASE)
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_API_KEY_RE = re.compile(r"\b(?:AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{16,}|sb_[a-z_]+_[A-Za-z0-9_-]{12,})\b")
_KV_SECRET_RE = re.compile(
    r"\b(api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret|authorization)\s*[:=]\s*[^\s,;\"']+",
    re.IGNORECASE,
)
_RAW_SQL_RE = re.compile(
    r"\b(?:SELECT\s+.+?\s+FROM\s+\w+|INSERT\s+INTO\s+\w+|UPDATE\s+\w+\s+SET\s+|DELETE\s+FROM\s+\w+)\b",
    re.IGNORECASE | re.DOTALL,
)
_TRACEBACK_RE = re.compile(
    r"(?:Traceback\s*\(most recent call last\):[\s\S]*|File\s+\"[^\"]+\",\s+line\s+\d+)",
    re.IGNORECASE,
)


def _is_sensitive_key(key: str) -> bool:
    lowered = key.strip().lower()
    if lowered in _ALLOWLISTED_KEYS:
        return False
    if lowered in _SENSITIVE_KEY_EXACT:
        return True
    return any(tok in lowered for tok in _SENSITIVE_KEY_TOKENS)


def _scrub_string(value: str) -> str:
    text = _BEARER_RE.sub(f"Bearer {REDACTED_VALUE}", value)
    text = _JWT_RE.sub(REDACTED_VALUE, text)
    text = _API_KEY_RE.sub(REDACTED_VALUE, text)
    text = _KV_SECRET_RE.sub(lambda m: f"{m.group(1)}={REDACTED_VALUE}", text)
    text = _RAW_SQL_RE.sub("[REDACTED_SQL]", text)
    text = _TRACEBACK_RE.sub("[REDACTED_TRACEBACK]", text)
    return text


def _sanitize_value(value: Any, *, key: str | None = None) -> Any:
    if key is not None and _is_sensitive_key(key):
        return REDACTED_VALUE

    if isinstance(value, BaseException):
        return f"[REDACTED_EXCEPTION:{type(value).__name__}]"

    if isinstance(value, AgentTrace):
        data = value.model_dump()
        sanitized = _sanitize_value(data)
        return AgentTrace.model_validate(sanitized)

    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            k_str = str(k)
            out[k_str] = _sanitize_value(v, key=k_str)
        return out

    if isinstance(value, list):
        return [_sanitize_value(item) for item in value]

    if isinstance(value, tuple):
        return [_sanitize_value(item) for item in value]

    if isinstance(value, str):
        # Preserve exact SHA-256 hex digests, case_id, chunk_id, event_type, timestamps
        if key in {"case_id", "chunk_id", "event_type", "timestamp", "sha256", "source_hash", "query_hmac", "sentence_hmac"}:
            return value
        return _scrub_string(value)

    if isinstance(value, (int, float, bool)) or value is None:
        return value

    return _scrub_string(str(value))


def sanitize_trace(trace: AgentTrace | dict[str, Any] | list[Any] | Any) -> Any:
    """Return a deep-sanitized copy of an AgentTrace or trace-metadata structure.

    Never mutates the input object and never stores original sensitive values
    in any secondary field.
    """
    if isinstance(trace, AgentTrace):
        return _sanitize_value(trace.model_copy(deep=True))
    return _sanitize_value(deepcopy(trace))
