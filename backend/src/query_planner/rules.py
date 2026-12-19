"""Deterministic decomposition rules and verified metadata filter helpers."""

from __future__ import annotations

import re
from typing import Any

SUPPORTED_FILTER_KEYS = frozenset(
    {
        "crime_type",
        "bail_outcome",
        "bail_type",
        "court",
        "bail_cancellation_case",
    }
)

GRANT_RE = re.compile(r"\b(grant|granted|granting|allow|allowed|allowing)\b", re.IGNORECASE)
REJECT_RE = re.compile(r"\b(reject|rejected|rejecting|deny|denied|denying|refuse|refused|dismiss|dismissed)\b", re.IGNORECASE)
COMPARE_RE = re.compile(r"\b(compare|comparison|versus|vs\.?|difference|differ|distinction|both)\b", re.IGNORECASE)

ANGLE_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "parity",
        re.compile(r"\b(parity|co-?accused|similarly\s+placed)\b", re.IGNORECASE),
        "parity with co-accused bail reasoning",
    ),
    (
        "long_incarceration",
        re.compile(
            r"\b(long\s+incarceration|prolonged\s+(?:custody|incarceration|detention)|"
            r"long\s+custody|period\s+of\s+custody|undertrial\s+detention)\b",
            re.IGNORECASE,
        ),
        "long incarceration prolonged custody bail reasoning",
    ),
    (
        "delay",
        re.compile(
            r"\b(investigation\s+delay|delay\s+in\s+(?:investigation|trial)|"
            r"prolonged\s+investigation|delayed\s+trial|delay)\b",
            re.IGNORECASE,
        ),
        "investigation delay trial delay bail reasoning",
    ),
    (
        "flight_risk",
        re.compile(r"\b(flight[-\s]+risk|abscond|absconding)\b", re.IGNORECASE),
        "flight risk absconding bail reasoning",
    ),
]


def sanitize_supported_filters(filters: dict[str, Any] | None) -> dict[str, Any]:
    """Keep only verified metadata filters supported by Supabase hybrid_search_rrf."""
    if not filters:
        return {}
    cleaned: dict[str, Any] = {}
    for key, val in filters.items():
        if key not in SUPPORTED_FILTER_KEYS or val is None:
            continue
        if isinstance(val, str):
            trimmed = val.strip()
            if not trimmed or trimmed.lower() in {"all", "any"}:
                continue
            cleaned[key] = trimmed
        elif isinstance(val, bool):
            if val:
                cleaned[key] = True
    return cleaned


def extract_context_terms(raw_query: str) -> str:
    """Extract compact legal context (offence, sections, bail) without mutating raw_query."""
    cleaned = re.sub(
        r"\b(compare|comparison|between|versus|vs\.?|and|or|grounds|for|in|of|the|how|do|does|what|when|why|influence|decisions|considerations|with)\b",
        " ",
        raw_query,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ?.,;")
    return cleaned or raw_query.strip()
