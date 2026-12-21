"""Phase 4: Hybrid semantic + FTS + metadata retrieval via Supabase RRF.

Uses lazy-loaded, cached singletons for FastEmbed (BAAI/bge-small-en-v1.5,
ONNX Runtime, threads=1) and Supabase client to stay safely under Render's
512 MB RAM ceiling.
"""

from __future__ import annotations

import functools
import os
import re
import threading
from typing import Any

from dotenv import load_dotenv
from fastembed import TextEmbedding
from supabase import Client, ClientOptions, create_client

from src.constants import DB_QUERY_TIMEOUT_SECONDS

load_dotenv()

EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
FASTEMBED_CACHE_DIR = os.getenv("FASTEMBED_CACHE_DIR", "./fastembed_cache")
MAX_QUERY_CHARS = 2000
DEFAULT_TOP_K = 8

ALLOWED_FILTER_FIELDS = frozenset(
    {"crime_type", "bail_outcome", "bail_type", "court", "bail_cancellation_case"}
)
ALLOWED_FILTER_OPERATORS = frozenset({"eq"})
_SQLI_PATTERN = re.compile(
    r"(?:;|--|/\*|\*/|\b(?:union\s+select|drop\s+table|delete\s+from|insert\s+into|update\s+\w+\s+set|or\s+1\s*=\s*1)\b)",
    re.IGNORECASE,
)


class FilterValidationError(ValueError):
    """Raised when planner or caller metadata filters fail strict allowlist validation."""


def validate_metadata_filters(filters: dict[str, Any] | None) -> dict[str, Any]:
    """Validate metadata filters against explicit field, operator, and type allowlists.

    Never silently drops invalid fields/operators; always raises FilterValidationError.
    """
    if filters is None:
        return {}
    if not isinstance(filters, dict):
        raise FilterValidationError("Filters must be a JSON object.")

    validated: dict[str, Any] = {}
    for raw_key, raw_val in filters.items():
        if not isinstance(raw_key, str) or raw_key not in ALLOWED_FILTER_FIELDS:
            raise FilterValidationError(f"Unsupported metadata filter field: {raw_key!r}")

        if raw_val is None:
            continue

        # Support optional explicit operator dict {"eq": value}; reject all other operators/nested dicts
        if isinstance(raw_val, dict):
            if len(raw_val) != 1:
                raise FilterValidationError(f"Malformed operator structure for {raw_key!r}.")
            op, inner_val = next(iter(raw_val.items()))
            if op not in ALLOWED_FILTER_OPERATORS:
                raise FilterValidationError(f"Unsupported filter operator {op!r} for {raw_key!r}.")
            raw_val = inner_val

        if raw_key == "bail_cancellation_case":
            if type(raw_val) is not bool:
                raise FilterValidationError(f"Filter {raw_key!r} must be a boolean.")
            validated[raw_key] = raw_val
            continue

        if not isinstance(raw_val, str):
            raise FilterValidationError(f"Filter {raw_key!r} must be a string.")
        cleaned = raw_val.strip()
        if len(cleaned) > 120:
            raise FilterValidationError(f"Filter {raw_key!r} exceeds maximum length.")
        if _SQLI_PATTERN.search(cleaned):
            raise FilterValidationError(f"Filter {raw_key!r} contains disallowed characters.")
        validated[raw_key] = cleaned

    return validated

_CRIME_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(narcotics|ndps|ganja|heroin|charas|opium|contraband|drug)\b", re.I), "Narcotics"),
    (re.compile(r"\battempt\s+to\s+murder\b", re.I), "Attempt to Murder"),
    (re.compile(r"\b(murder|homicide|302)\b", re.I), "Murder"),
    (re.compile(r"\b(cheating|fraud|forgery|scam|420|embezzlement)\b", re.I), "Fraud or Cheating"),
    (re.compile(r"\b(dowry|498a|304b)\b", re.I), "Dowry Harassment"),
    (re.compile(r"\bdomestic\s+(violence|cruelty)\b", re.I), "Domestic Violence"),
    (re.compile(r"\b(sexual|rape|pocso|376|molestation)\b", re.I), "Sexual Offense"),
    (re.compile(r"\b(theft|robbery|dacoity|379|392|395)\b", re.I), "Theft or Robbery"),
    (re.compile(r"\b(cyber|phishing|online\s+fraud|it\s+act)\b", re.I), "Cyber Crime"),
    (re.compile(r"\b(extortion|384|386)\b", re.I), "Extortion"),
    (re.compile(r"\b(kidnapping|abduction|363|364a|366)\b", re.I), "Kidnapping"),
]

_COURT_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bsupreme\s+court\b", re.I), "Supreme Court of India"),
    (re.compile(r"\bdelhi\s+high\s+court\b", re.I), "Delhi High Court"),
    (re.compile(r"\bbombay\s+high\s+court\b", re.I), "Bombay High Court"),
    (re.compile(r"\ballahabad\s+high\s+court\b", re.I), "Allahabad High Court"),
    (re.compile(r"\bpatna\s+high\s+court\b", re.I), "Patna High Court"),
    (re.compile(r"\bkarnataka\s+high\s+court\b", re.I), "Karnataka High Court"),
    (re.compile(r"\bmadras\s+high\s+court\b", re.I), "Madras High Court"),
    (re.compile(r"\bgujarat\s+high\s+court\b", re.I), "Gujarat High Court"),
]


_EMBEDDER_LOCK = threading.Lock()
_EMBEDDER_SINGLETON: TextEmbedding | None = None


def get_cached_embedder(threads: int = 1) -> TextEmbedding:
    """Thread-safe singleton loader for FastEmbed ONNX (cache_dir=./fastembed_cache, threads=1)."""
    global _EMBEDDER_SINGLETON
    if _EMBEDDER_SINGLETON is None:
        with _EMBEDDER_LOCK:
            if _EMBEDDER_SINGLETON is None:
                _EMBEDDER_SINGLETON = TextEmbedding(
                    model_name=EMBEDDING_MODEL,
                    cache_dir=FASTEMBED_CACHE_DIR,
                    threads=threads,
                )
    return _EMBEDDER_SINGLETON


@functools.lru_cache(maxsize=1)
def get_cached_supabase() -> Client:
    """Lazy-load and cache Supabase client (supports SUPABASE_SERVICE_ROLE_KEY or SUPABASE_KEY)."""
    url = os.getenv("SUPABASE_URL", "").strip()
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.getenv("SUPABASE_KEY", "").strip()
    )
    if not url or "your-project" in url or not key or "your_supabase" in key:
        raise ValueError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_KEY) must be set."
        )
    return create_client(
        url,
        key,
        options=ClientOptions(
            postgrest_client_timeout=DB_QUERY_TIMEOUT_SECONDS,
            postgrest_client_retry=False,
        ),
    )


def parse_query_intent(query: str) -> dict[str, Any]:
    """Deterministically extract implicit metadata filters from query text."""
    intent: dict[str, Any] = {}
    q = query.strip()
    if not q:
        return intent

    for pattern, crime_label in _CRIME_PATTERNS:
        if pattern.search(q):
            intent["crime_type"] = crime_label
            break

    if re.search(r"\b(reject|rejected|rejecting|deny|denied|denying|refuse|refused|dismiss|dismissed)\b", q, re.I):
        intent["bail_outcome"] = "Rejected"
    elif re.search(r"\b(grant|granted|granting|allow|allowed|allowing)\b", q, re.I):
        if not re.search(r"\b(cancel|cancellation|cancelled|revoked)\b", q, re.I):
            intent["bail_outcome"] = "Granted"

    if re.search(r"\b(anticipatory|pre-arrest|438)\b", q, re.I):
        intent["bail_type"] = "Anticipatory"
    elif re.search(r"\binterim\b", q, re.I):
        intent["bail_type"] = "Interim"
    elif re.search(r"\bregular\s+bail\b", q, re.I):
        intent["bail_type"] = "Regular"

    if re.search(r"\b(cancel|cancellation|cancelled|revoke|revocation)\b", q, re.I):
        intent["bail_cancellation_case"] = True

    for pattern, court_name in _COURT_PATTERNS:
        if pattern.search(q):
            intent["court"] = court_name
            break

    return intent


def merge_filters(
    explicit_filters: dict[str, Any] | None,
    parsed_intent: dict[str, Any],
) -> dict[str, Any]:
    """Merge parsed query intent with validated explicit UI filters (explicit overrides)."""
    validated_explicit = validate_metadata_filters(explicit_filters)
    merged = dict(parsed_intent)
    for key, val in validated_explicit.items():
        if isinstance(val, str):
            cleaned = val.strip()
            if not cleaned or cleaned.lower() in {"all", "any"}:
                merged.pop(key, None)
                continue
            if key == "bail_outcome" and cleaned.lower() == "cancelled":
                merged["bail_cancellation_case"] = True
                merged.pop("bail_outcome", None)
                continue
            merged[key] = cleaned
        elif isinstance(val, bool) and val:
            merged[key] = True
    return validate_metadata_filters(merged)


def _suggest_relaxations(active_filters: dict[str, Any]) -> list[str]:
    suggestions: list[str] = []
    priority = [
        ("court", "Set Court filter to 'All' to search across all High Courts and Supreme Court"),
        ("bail_type", "Set Bail Type filter to 'All'"),
        ("bail_outcome", "Set Bail Outcome filter to 'All'"),
        ("bail_cancellation_case", "Include non-cancellation bail orders"),
        ("crime_type", "Set Crime Type filter to 'All' or broaden your query"),
    ]
    for key, msg in priority:
        if key in active_filters:
            suggestions.append(msg)
    if not suggestions:
        suggestions.append("Broaden your query terms or use fewer specific legal keywords")
    return suggestions


def retrieve_judgments(
    query: str,
    filters: dict[str, Any] | None = None,
    k: int = DEFAULT_TOP_K,
    supabase_client: Any | None = None,
    embedder: Any | None = None,
) -> dict[str, Any]:
    """Execute hybrid search (pgvector + FTS + metadata filters) via Supabase RRF."""
    normalized_query = re.sub(r"\s+", " ", query).strip()[:MAX_QUERY_CHARS]
    parsed_intent = parse_query_intent(normalized_query)
    active_filters = validate_metadata_filters(merge_filters(filters, parsed_intent))

    if not normalized_query:
        return {
            "status": "no_match",
            "query": normalized_query,
            "active_filters": active_filters,
            "count": 0,
            "results": [],
            "no_match_message": "Empty query provided. Please enter a bail reasoning question.",
            "suggested_relaxations": ["Enter a natural-language question or select a starter prompt"],
        }

    emb = embedder or get_cached_embedder(threads=1)
    client = supabase_client or get_cached_supabase()

    q_vec = next(emb.embed([normalized_query], batch_size=1)).tolist()
    rpc_params = {
        "query_embedding": q_vec,
        "query_text": normalized_query,
        "filter_crime_type": active_filters.get("crime_type"),
        "filter_bail_outcome": active_filters.get("bail_outcome"),
        "filter_bail_type": active_filters.get("bail_type"),
        "filter_court": active_filters.get("court"),
        "filter_bail_cancellation": active_filters.get("bail_cancellation_case"),
        "match_count": max(k * 2, 16),
        "rrf_k": 60,
    }

    resp = client.rpc("hybrid_search_rrf", rpc_params).execute()
    rows = resp.data or []

    deduped: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    for row in rows:
        cid = str(row.get("case_id") or "").strip()
        chunk_id = str(row.get("id") or "").strip()
        dedup_key = f"chunk::{chunk_id}" if chunk_id else f"case::{cid}"
        if not (chunk_id or cid) or dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        item: dict[str, Any] = {
            "case_id": cid,
            "case_title": row.get("case_title") or "Unknown",
            "court": row.get("court") or "Unknown",
            "region": row.get("region") or "Unknown",
            "date": row.get("date") or "Unknown",
            "crime_type": row.get("crime_type") or "Unknown",
            "bail_type": row.get("bail_type") or "Unknown",
            "bail_outcome": row.get("bail_outcome") or "Unknown",
            "bail_cancellation_case": bool(row.get("bail_cancellation_case", False)),
            "ipc_sections": row.get("ipc_sections") or "Unknown",
            "bns_mapped_sections": row.get("bns_mapped_sections") or "Unknown",
            "bnss_mapped_sections": row.get("bnss_mapped_sections") or "Unknown",
            "special_laws": row.get("special_laws") or "Unknown",
            "prior_cases": row.get("prior_cases") or "Unknown",
            "chunk_text": row.get("chunk_text") or "",
            "rrf_score": round(float(row.get("rrf_score") or 0.0), 6),
        }
        if chunk_id:
            item["chunk_id"] = chunk_id
        deduped.append(item)
        if len(deduped) >= k:
            break

    count = len(deduped)
    if count == 0:
        filter_desc = ", ".join(f"{fk}={fv}" for fk, fv in active_filters.items()) or "none"
        return {
            "status": "no_match",
            "query": normalized_query,
            "active_filters": active_filters,
            "count": 0,
            "results": [],
            "no_match_message": (
                f"No matching judgments were found in the indexed corpus for active filters ({filter_desc})."
            ),
            "suggested_relaxations": _suggest_relaxations(active_filters),
        }

    status = "low_evidence" if count < 3 else "ok"
    return {
        "status": status,
        "query": normalized_query,
        "active_filters": active_filters,
        "count": count,
        "results": deduped,
        "no_match_message": None,
        "suggested_relaxations": [],
    }
