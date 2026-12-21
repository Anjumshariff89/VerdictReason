"""VerdictReason FastAPI backend entrypoint."""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import sys
import time
import traceback
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
import threading

BACKEND_DIR = Path(__file__).resolve().parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv
from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from postgrest.exceptions import APIError as PostgrestAPIError

from src.auditor_gate import audit, build_safe_fallback, sanitize_trace
from src.constants import (
    MAX_RETRIEVAL_RETRIES,
    MAX_TOTAL_RETRIEVAL_CALLS,
    REQUEST_TIMEOUT_SECONDS,
    RETRY_WALL_CLOCK_BUDGET_SECONDS,
)
from src.auth import (
    AuthError,
    ForgotPasswordRequest,
    LoginRequest,
    register_with_password,
    send_password_reset,
    sign_in_with_password,
    sign_out_token,
    verify_access_token,
)
from src.evidence_critic import evaluate_coverage, merge_passages, reformulate_query
from src.evidence_critic.critic import (
    classify_passage_source_type,
    classify_query_intent_mode,
    filter_verified_statutory_results,
    is_passage_verified,
)
from src.generator import synthesize_reasoning
from src.guardrails import RESEARCH_DISCLAIMER, validate_query
from src.query_planner import execute_query_plan, plan_queries
from src.research_store import (
    CollectionCreateRequest,
    CollectionItemAddRequest,
    CollectionRenameRequest,
    PersistenceError,
    SaveHistoryRequest,
    SaveResearchRequest,
    add_collection_item,
    clear_research_history,
    create_collection,
    create_research_history,
    create_saved_research,
    delete_collection,
    delete_research_history_item,
    delete_saved_research_item,
    get_saved_research_item,
    list_collections,
    list_research_history,
    list_saved_research,
    remove_collection_item,
    rename_collection,
)
from src.retriever import FilterValidationError, get_cached_embedder, retrieve_judgments
from src.schemas import (
    AgentTrace,
    AnalyzeRequest,
    AnalyzeResponse,
    CitationAuditTraceInfo,
    EvidenceTraceInfo,
    RetrievalTraceInfo,
    RetrieveRequest,
    RetrieveResponse,
    TraceStage,
)
from src.statutory_resolver import StatutoryResolver, StatutoryResolverResult

logger = logging.getLogger("verdictreason.api")
_STATUTORY_RESOLVER: StatutoryResolver | None = None

DEFAULT_LOCAL_CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
_STRICT_ENVIRONMENTS = {"staging", "stage", "production", "prod"}
MIN_HMAC_SECRET_LENGTH = 32


def get_environment() -> str:
    """Return normalized deployment environment name (defaults to 'development')."""
    return (os.getenv("ENVIRONMENT", "development") or "development").strip().lower()


def is_strict_environment(env: str | None = None) -> bool:
    """Return True for staging/production environments that must fail closed."""
    resolved = (env if env is not None else get_environment()).strip().lower()
    return resolved in _STRICT_ENVIRONMENTS


def validate_hmac_config(env: str | None = None) -> None:
    """Validate AUDIT_HMAC_SECRET in staging/production without exposing the secret."""
    if not is_strict_environment(env):
        return
    secret = os.getenv("AUDIT_HMAC_SECRET", "").strip()
    if not secret:
        raise RuntimeError(
            "AUDIT_HMAC_SECRET must be set to a non-empty value in staging/production."
        )
    if len(secret) < MIN_HMAC_SECRET_LENGTH:
        raise RuntimeError(
            f"AUDIT_HMAC_SECRET must be at least {MIN_HMAC_SECRET_LENGTH} characters in staging/production."
        )


def resolve_cors_config(*, strict: bool | None = None) -> tuple[list[str], bool]:
    """Resolve CORS origins and allow_credentials from ALLOWED_ORIGINS."""
    strict_mode = is_strict_environment() if strict is None else strict
    raw = os.getenv("ALLOWED_ORIGINS", "")
    origins = [item.strip() for item in raw.split(",") if item.strip()]

    if strict_mode:
        if not origins:
            raise RuntimeError(
                "ALLOWED_ORIGINS must be explicitly configured in staging/production."
            )
        if "*" in origins:
            raise RuntimeError(
                "ALLOWED_ORIGINS must not contain wildcard '*' in staging/production."
            )
    elif not origins:
        origins = list(DEFAULT_LOCAL_CORS_ORIGINS)

    allow_credentials = bool(origins) and "*" not in origins
    return origins, allow_credentials


def validate_security_config() -> None:
    """Validate required security configuration during application startup."""
    env = get_environment()
    validate_hmac_config(env)
    resolve_cors_config(strict=is_strict_environment(env))


def _get_statutory_resolver() -> StatutoryResolver:
    global _STATUTORY_RESOLVER
    if _STATUTORY_RESOLVER is None:
        _STATUTORY_RESOLVER = StatutoryResolver()
    return _STATUTORY_RESOLVER


def _hmac_query(query: str) -> str | None:
    secret = os.getenv("AUDIT_HMAC_SECRET", "").strip()
    if not secret:
        return None
    return hmac.new(secret.encode("utf-8"), query.encode("utf-8"), hashlib.sha256).hexdigest()


def _build_pipeline_stages(
    *,
    guardrail_status: str = "completed",
    guardrail_detail: str | None = None,
    resolver_status: str = "completed",
    resolver_detail: str | None = None,
    planner_status: str = "completed",
    planner_detail: str | None = None,
    retrieval_status: str = "completed",
    retrieval_detail: str | None = None,
    evidence_status: str = "completed",
    evidence_detail: str | None = None,
    synthesis_status: str = "completed",
    synthesis_detail: str | None = None,
    auditor_status: str = "completed",
    auditor_detail: str | None = None,
) -> list[TraceStage]:
    return [
        TraceStage(id="query_received", label="Query received", status="completed", detail="Query accepted for pipeline execution."),
        TraceStage(id="guardrail_validation", label="Guardrail validation", status=guardrail_status, detail=guardrail_detail),  # type: ignore[arg-type]
        TraceStage(id="statutory_resolver", label="Statutory resolver", status=resolver_status, detail=resolver_detail),  # type: ignore[arg-type]
        TraceStage(id="query_planning", label="Query planning", status=planner_status, detail=planner_detail),  # type: ignore[arg-type]
        TraceStage(id="hybrid_retrieval", label="Hybrid retrieval", status=retrieval_status, detail=retrieval_detail),  # type: ignore[arg-type]
        TraceStage(id="evidence_evaluation", label="Evidence evaluation", status=evidence_status, detail=evidence_detail),  # type: ignore[arg-type]
        TraceStage(id="gemini_synthesis", label="Gemini synthesis", status=synthesis_status, detail=synthesis_detail),  # type: ignore[arg-type]
        TraceStage(id="auditor_gate", label="Auditor Gate", status=auditor_status, detail=auditor_detail),  # type: ignore[arg-type]
    ]


def finalize_response(
    raw_llm_payload: dict[str, object] | str | AnalyzeResponse,
    *,
    query: str,
    retrieved_case_ids: set[str],
    resolver_result: StatutoryResolverResult,
    sub_queries_executed: list[str] | None = None,
    retry_fired: bool = False,
    retry_reason: str | None = None,
    coverage_status: str = "sufficient",
    total_passages_before_dedup: int | None = None,
    evidence_explanation: str | None = None,
) -> AnalyzeResponse:
    """Single non-bypassable choke point for all LLM-derived /api/analyze responses."""
    try:
        audited_response, audit_log = audit(
            raw_llm_payload,
            retrieved_case_ids,
            resolver_result,
        )
    except Exception:
        audited_response, audit_log = build_safe_fallback(
            query=query,
            statutory_resolver_result=resolver_result,
            fallback_reason="AUDITOR_INTERNAL_ERROR",
        )

    if audited_response.status == "abstained":
        guardrail_status = "abstained"
    elif audit_log.fallback_used or audited_response.status == "fallback":
        guardrail_status = "fallback"
    elif (
        audit_log.dropped_case_ids
        or audit_log.stripped_sentences
        or audit_log.removed_groups
    ):
        guardrail_status = "redacted"
    else:
        guardrail_status = "passed"

    retrieved_cases = audited_response.retrieved_cases or []
    unique_case_ids = {str(c.case_id) for c in retrieved_cases if c.case_id}
    dedup_count = len(retrieved_cases)
    total_count = total_passages_before_dedup if total_passages_before_dedup is not None else dedup_count
    sub_qs = sub_queries_executed if sub_queries_executed is not None else [query]

    raw_cited = raw_llm_payload.get("cited_cases") if isinstance(raw_llm_payload, dict) else []
    dropped_count = len(audit_log.dropped_case_ids or [])
    matched_count = len(audited_response.cited_cases or [])
    checked_count = max(matched_count + dropped_count, len(raw_cited) if isinstance(raw_cited, list) else 0)

    is_abstained = audited_response.status == "abstained"
    is_fallback = audited_response.status == "fallback"
    raw_status = raw_llm_payload.get("status") if isinstance(raw_llm_payload, dict) else None
    audit_failed = bool(audit_log.fallback_used and raw_status == "ok")

    if is_abstained:
        synth_stage_status = "skipped"
        synth_detail = "Skipped because evidence was insufficient or unverified statutory text was requested."
        auditor_stage_status = "skipped"
        auditor_detail = "Skipped because no LLM synthesis was generated."
        user_msg = audited_response.no_match_message or (
            "The retrieved judgments did not provide enough supporting material to generate a reliable answer."
        )
    elif is_fallback:
        synth_stage_status = "failed"
        synth_detail = audited_response.fallback_reason or "Gemini synthesis failed; returning retrieved cases only."
        auditor_stage_status = "failed" if audit_failed else "completed"
        auditor_detail = (
            "Generated response did not pass citation-reference checks."
            if audit_failed
            else "Fallback verified; no ungrounded synthesis surfaced."
        )
        user_msg = (
            "The generated response did not pass citation-reference checks; showing retrieved cases only."
            if audit_failed
            else "Response generation failed; showing retrieved judicial orders without AI synthesis."
        )
    else:
        synth_stage_status = "completed"
        synth_detail = "Grounded thematic summary generated."
        auditor_stage_status = "completed"
        auditor_detail = (
            f"Checked {checked_count} reference(s); matched {matched_count}, removed {dropped_count}."
        )
        user_msg = None

    audited_response.agent_trace = sanitize_trace(
        AgentTrace(
            sub_queries_executed=sub_qs,
            retry_fired=retry_fired,
            retry_reason=retry_reason,
            coverage_status=coverage_status,  # type: ignore[arg-type]
            retrieved_case_count=dedup_count,
            verified_citation_count=matched_count,
            guardrail_status=guardrail_status,  # type: ignore[arg-type]
            stages=_build_pipeline_stages(
                guardrail_status="completed",
                guardrail_detail="Pre-query scope and safety checks passed.",
                resolver_status="completed",
                resolver_detail=f"Transition context: {resolver_result.status}.",
                planner_status="completed",
                planner_detail=f"Executed {len(sub_qs)} retrieval sub-quer{'y' if len(sub_qs) == 1 else 'ies'}.",
                retrieval_status="completed",
                retrieval_detail=f"Retrieved {dedup_count} passage(s) across {len(unique_case_ids)} unique case(s).",
                evidence_status="completed",
                evidence_detail=evidence_explanation or f"Evidence evaluation: {coverage_status}.",
                synthesis_status=synth_stage_status,
                synthesis_detail=synth_detail,
                auditor_status=auditor_stage_status,
                auditor_detail=auditor_detail,
            ),
            retrieval_info=RetrievalTraceInfo(
                total_passages=total_count,
                unique_cases=len(unique_case_ids),
                semantic_status="Executed (Hybrid RPC)" if dedup_count >= 0 else "Not available",
                keyword_status="Executed (Hybrid RPC)" if dedup_count >= 0 else "Not available",
                filters_applied=dict(audited_response.active_filters or {}),
                retry_attempted=retry_fired,
                deduplicated_passages=dedup_count,
            ),
            evidence_info=EvidenceTraceInfo(
                status=coverage_status,  # type: ignore[arg-type]
                explanation=(
                    "The retrieved judgments did not provide enough supporting material to generate a reliable answer."
                    if coverage_status == "insufficient" or is_abstained
                    else (evidence_explanation or f"Coverage classified as {coverage_status}.")
                ),
                retry_attempted=retry_fired,
                proceeded_to_generation=not is_abstained,
                abstained=is_abstained,
            ),
            citation_audit=CitationAuditTraceInfo(
                references_checked=checked_count,
                references_matched=matched_count,
                unsupported_removed=dropped_count,
                audit_status=guardrail_status,
                failure_explanation=(
                    "Generated response failed citation-reference verification and fell back to retrieved cases."
                    if audit_failed
                    else (
                        f"Removed {dropped_count} unsupported reference(s) not present in retrieved case evidence."
                        if dropped_count > 0
                        else None
                    )
                ),
            ),
            user_message=user_msg,
        )
    )

    logger.info(
        json.dumps(
            {
                "event": "auditor_gate",
                "query_hmac": _hmac_query(query),
                "audit_log": sanitize_trace(audit_log.model_dump()),
            }
        )
    )
    return audited_response

load_dotenv(BACKEND_DIR / ".env")
load_dotenv(REPO_ROOT / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Validate security config and initialize FastEmbed singleton once at startup."""
    validate_security_config()
    try:
        get_cached_embedder(threads=1)
    except Exception as exc:
        logger.error(
            json.dumps(
                {
                    "event": "startup_embedder_error",
                    "error_type": type(exc).__name__,
                }
            )
        )
    yield


_RATE_LIMITED_PATHS = {"/api/analyze", "/api/retrieve"}
DEFAULT_MAX_REQUEST_BODY_BYTES = 65536
DEFAULT_RATE_LIMIT_REQUESTS = 60
DEFAULT_RATE_LIMIT_WINDOW_SECONDS = 60


class _PayloadTooLargeError(Exception):
    """Internal signal raised by pure-ASGI receive wrapper when body exceeds limit."""


def _parse_positive_int_env(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        val = int(raw)
        return val if val > 0 else default
    except ValueError:
        return default


def _get_trusted_proxy_ips() -> set[str]:
    raw = os.getenv("TRUSTED_PROXY_IPS", "")
    return {item.strip() for item in raw.split(",") if item.strip()}


def resolve_client_ip(scope: dict[str, object]) -> str:
    """Resolve client IP, trusting X-Forwarded-For only when peer is in TRUSTED_PROXY_IPS."""
    client = scope.get("client")
    direct_ip = client[0] if isinstance(client, (tuple, list)) and client else "unknown"
    trusted = _get_trusted_proxy_ips()
    if direct_ip not in trusted:
        return direct_ip

    headers = scope.get("headers") or []
    xff = ""
    for k, v in headers:  # type: ignore[misc]
        if k.lower() == b"x-forwarded-for":
            xff = v.decode("latin-1")
            break
    if not xff:
        return direct_ip

    parts = [p.strip() for p in xff.split(",") if p.strip()]
    for ip in reversed(parts):
        if ip not in trusted:
            return ip
    return parts[0] if parts else direct_ip


class InMemoryRateLimiter:
    """Single-process sliding-window per-IP rate limiter.

    Limitation: in-memory state is per-worker-process; multi-worker deployments
    without a shared store (e.g. Redis) enforce limits independently per worker.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()

    def check(self, key: str, *, limit: int, window_seconds: int) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0


_RATE_LIMITER = InMemoryRateLimiter()


def reset_rate_limiter() -> None:
    """Clear in-memory rate-limit counters (intended for deterministic tests)."""
    _RATE_LIMITER.reset()


class RequestBodySizeLimitMiddleware:
    """Pure ASGI middleware enforcing MAX_REQUEST_BODY_BYTES without unbounded buffering."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http" or scope.get("method") != "POST" or scope.get("path") not in _RATE_LIMITED_PATHS:
            await self.app(scope, receive, send)
            return

        max_bytes = _parse_positive_int_env("MAX_REQUEST_BODY_BYTES", DEFAULT_MAX_REQUEST_BODY_BYTES)
        for k, v in scope.get("headers") or []:
            if k.lower() == b"content-length":
                try:
                    if int(v.decode("latin-1").strip()) > max_bytes:
                        resp = JSONResponse(
                            status_code=413,
                            content={"status": "error", "detail": "Request payload exceeds maximum allowed size."},
                        )
                        await resp(scope, receive, send)
                        return
                except ValueError:
                    pass

        total_bytes = 0
        too_large = False
        sent_413 = False

        async def wrapped_receive():
            nonlocal total_bytes, too_large
            if too_large:
                return {"type": "http.request", "body": b"", "more_body": False}
            message = await receive()
            if message.get("type") == "http.request":
                total_bytes += len(message.get("body", b""))
                if total_bytes > max_bytes:
                    too_large = True
                    return {"type": "http.request", "body": b"", "more_body": False}
            return message

        async def tracked_send(message):
            nonlocal sent_413
            if too_large:
                if not sent_413:
                    sent_413 = True
                    resp = JSONResponse(
                        status_code=413,
                        content={"status": "error", "detail": "Request payload exceeds maximum allowed size."},
                    )
                    await resp(scope, receive, send)
                return
            await send(message)

        await self.app(scope, wrapped_receive, tracked_send)


class RateLimitMiddleware:
    """Pure ASGI per-IP rate-limiting middleware for POST /api/analyze and /api/retrieve."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") != "http" or scope.get("method") != "POST" or scope.get("path") not in _RATE_LIMITED_PATHS:
            await self.app(scope, receive, send)
            return

        limit = _parse_positive_int_env("RATE_LIMIT_REQUESTS_PER_MINUTE", DEFAULT_RATE_LIMIT_REQUESTS)
        window = _parse_positive_int_env("RATE_LIMIT_WINDOW_SECONDS", DEFAULT_RATE_LIMIT_WINDOW_SECONDS)
        client_ip = resolve_client_ip(scope)
        allowed, retry_after = _RATE_LIMITER.check(client_ip, limit=limit, window_seconds=window)
        if not allowed:
            resp = JSONResponse(
                status_code=429,
                headers={"Retry-After": str(retry_after)},
                content={"status": "error", "detail": "Rate limit exceeded. Please try again later."},
            )
            await resp(scope, receive, send)
            return

        await self.app(scope, receive, send)


app = FastAPI(
    title="VerdictReason API",
    description="AI-Powered Court Reasoning Analyser for Indian Bail Jurisprudence",
    version="0.1.0",
    lifespan=lifespan,
)

_cors_origins, _cors_allow_credentials = resolve_cors_config(strict=False)


@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return sanitized structured JSON on unexpected errors so CORSMiddleware headers stay intact."""
    logger.error(
        json.dumps(
            {
                "event": "unhandled_exception",
                "error_type": type(exc).__name__,
                "path": request.url.path,
            }
        )
    )
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "detail": "An internal server error occurred. Please try again later.",
        },
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Health-check endpoint for local and Render monitoring."""
    return {"status": "ok", "service": "VerdictReason API"}


@app.post("/api/retrieve", response_model=RetrieveResponse)
def retrieve_endpoint(payload: RetrieveRequest) -> RetrieveResponse | JSONResponse:
    """Hybrid semantic + FTS + metadata retrieval via Supabase RRF."""
    filters = payload.filters.model_dump(exclude_none=True) if payload.filters else None
    try:
        result = retrieve_judgments(query=payload.query, filters=filters, k=payload.k)
        raw_results = list(result.get("results") or [])
        safe_results = filter_verified_statutory_results(raw_results)
        if len(safe_results) != len(raw_results):
            result = {
                **result,
                "results": safe_results,
                "count": len(safe_results),
                "status": "no_match" if not safe_results else result.get("status", "ok"),
            }
        return RetrieveResponse(**result)
    except FilterValidationError:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "detail": "Invalid metadata filter."},
        )
    except (ValueError, PostgrestAPIError, Exception) as exc:
        logger.error(
            json.dumps(
                {
                    "event": "retrieval_error",
                    "endpoint": "/api/retrieve",
                    "error_type": type(exc).__name__,
                }
            )
        )
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "query": payload.query,
                "active_filters": filters or {},
                "count": 0,
                "results": [],
                "no_match_message": "Retrieval service is temporarily unavailable. Please try again shortly.",
                "suggested_relaxations": [
                    "Retry the search in a moment or simplify active filters."
                ],
            },
        )


@app.post("/api/analyze", response_model=AnalyzeResponse)
def analyze_endpoint(payload: AnalyzeRequest) -> AnalyzeResponse | JSONResponse:
    """Pre-guardrails -> hybrid retrieval -> Gemini synthesis -> post-guardrails."""
    pre = validate_query(payload.query)
    if not pre["allowed"]:
        return AnalyzeResponse(
            status="blocked",
            query=payload.query,
            block_reason=pre["reason"],
            no_match_message=pre["message"],
            disclaimer=RESEARCH_DISCLAIMER,
            agent_trace=sanitize_trace(
                AgentTrace(
                    sub_queries_executed=[],
                    retry_fired=False,
                    coverage_status="insufficient",
                    retrieved_case_count=0,
                    verified_citation_count=0,
                    guardrail_status="abstained",
                    stages=_build_pipeline_stages(
                        guardrail_status="failed",
                        guardrail_detail=pre["message"],
                        resolver_status="skipped",
                        resolver_detail="Skipped after guardrail block.",
                        planner_status="skipped",
                        planner_detail="Skipped after guardrail block.",
                        retrieval_status="skipped",
                        retrieval_detail="Skipped after guardrail block.",
                        evidence_status="skipped",
                        evidence_detail="Skipped after guardrail block.",
                        synthesis_status="skipped",
                        synthesis_detail="Skipped after guardrail block.",
                        auditor_status="skipped",
                        auditor_detail="Skipped after guardrail block.",
                    ),
                    user_message="This query could not proceed because it falls outside supported research scope or violates a guardrail.",
                )
            ),
        )

    t_start = time.perf_counter()
    filters = payload.filters.model_dump(exclude_none=True) if payload.filters else None

    try:
        initial_resolver = _get_statutory_resolver().resolve(query_text=payload.query)
    except Exception as exc:
        logger.warning(
            json.dumps(
                {
                    "event": "statutory_resolver_error",
                    "error_code": type(exc).__name__,
                }
            )
        )
        initial_resolver = StatutoryResolverResult(
            transition_notice=None,
            status="no_match",
            data_version="unavailable",
        )

    try:
        plan = plan_queries(
            payload.query,
            statutory_resolver_result=initial_resolver,
            base_filters=filters,
        )
    except FilterValidationError:
        return JSONResponse(
            status_code=400,
            content={"status": "error", "detail": "Invalid metadata filter."},
        )

    try:
        if len(plan.subqueries) == 1:
            sq = plan.subqueries[0]
            retrieval = retrieve_judgments(
                query=sq.query,
                filters=sq.filters or None,
                k=payload.k,
            )
            retrieved_results = filter_verified_statutory_results(
                list(retrieval.get("results") or [])
            )
            if not retrieved_results and retrieval.get("status") != "no_match":
                retrieval = {
                    **retrieval,
                    "status": "no_match",
                    "count": 0,
                    "results": [],
                    "no_match_message": "No verified matching passages were found in the indexed corpus for the active filters.",
                }
            sub_queries_executed: list[str] = [sq.query]
        else:
            merged = execute_query_plan(
                plan,
                retrieve_fn=retrieve_judgments,
                k=payload.k,
                t_start=t_start,
                time_budget_seconds=RETRY_WALL_CLOCK_BUDGET_SECONDS,
            )
            retrieved_results = filter_verified_statutory_results(merged.passages)
            sub_queries_executed = list(merged.sub_queries_executed)
            retrieval = {
                "status": (
                    "no_match"
                    if len(retrieved_results) == 0
                    else "low_evidence"
                    if len(retrieved_results) < 3
                    else "ok"
                ),
                "query": payload.query,
                "active_filters": filters or {},
                "count": len(retrieved_results),
                "results": retrieved_results,
                "no_match_message": (
                    None
                    if retrieved_results
                    else "No matching judgments were found in the indexed corpus for the active filters."
                ),
                "suggested_relaxations": (
                    []
                    if retrieved_results
                    else ["Broaden your query terms or relax active metadata filters."]
                ),
            }
    except (ValueError, PostgrestAPIError, Exception) as exc:
        logger.error(
            json.dumps(
                {
                    "event": "retrieval_error",
                    "endpoint": "/api/analyze",
                    "error_type": type(exc).__name__,
                }
            )
        )
        return JSONResponse(
            status_code=503,
            content=AnalyzeResponse(
                status="error",
                query=payload.query,
                active_filters=filters or {},
                no_match_message="Retrieval service is temporarily unavailable. Please try again shortly.",
                suggested_relaxations=[
                    "Retry the search in a moment or simplify active filters."
                ],
                disclaimer=RESEARCH_DISCLAIMER,
                agent_trace=sanitize_trace(
                    AgentTrace(
                        sub_queries_executed=[payload.query],
                        retry_fired=False,
                        coverage_status="insufficient",
                        retrieved_case_count=0,
                        verified_citation_count=0,
                        guardrail_status="fallback",
                        stages=_build_pipeline_stages(
                            guardrail_status="completed",
                            guardrail_detail="Pre-query scope and safety checks passed.",
                            resolver_status="completed",
                            resolver_detail=f"Transition context: {initial_resolver.status}.",
                            planner_status="completed",
                            planner_detail="Query plan prepared.",
                            retrieval_status="failed",
                            retrieval_detail="The system could not complete case retrieval.",
                            evidence_status="skipped",
                            evidence_detail="Skipped due to retrieval failure.",
                            synthesis_status="skipped",
                            synthesis_detail="Skipped due to retrieval failure.",
                            auditor_status="skipped",
                            auditor_detail="Skipped due to retrieval failure.",
                        ),
                        retrieval_info=RetrievalTraceInfo(
                            total_passages=0,
                            unique_cases=0,
                            semantic_status="Failed",
                            keyword_status="Failed",
                            filters_applied=filters or {},
                            retry_attempted=False,
                            deduplicated_passages=0,
                        ),
                        user_message="The system could not complete case retrieval. Please retry in a moment.",
                    )
                ),
            ).model_dump(),
        )

    if retrieval["status"] == "no_match":
        early_mode = classify_query_intent_mode(payload.query, initial_resolver)
        if early_mode == "pure_statutory":
            msg = (
                "Authoritative statutory material for the requested BSA/IEA provision is currently "
                "unavailable or pending legal verification; abstaining from statutory conclusions."
            )
            return AnalyzeResponse(
                status="abstained",
                query=retrieval["query"],
                active_filters=retrieval["active_filters"],
                no_match_message=msg,
                suggested_relaxations=[
                    "Official BSA statutory text requires qualified human legal verification before retrieval",
                    "Try a judicial bail-judgment query if researching High Court or Supreme Court orders",
                ],
                disclaimer=RESEARCH_DISCLAIMER,
                agent_trace=sanitize_trace(
                    AgentTrace(
                        sub_queries_executed=sub_queries_executed,
                        retry_fired=False,
                        coverage_status="insufficient",
                        retrieved_case_count=0,
                        verified_citation_count=0,
                        guardrail_status="abstained",
                        stages=_build_pipeline_stages(
                            guardrail_status="completed",
                            guardrail_detail="Pre-query scope and safety checks passed.",
                            resolver_status="completed",
                            resolver_detail=f"Transition context: {initial_resolver.status}.",
                            planner_status="completed",
                            planner_detail=f"Executed {len(sub_queries_executed)} sub-query.",
                            retrieval_status="completed",
                            retrieval_detail="0 verified statutory passages returned.",
                            evidence_status="completed",
                            evidence_detail="Abstained: verified BSA/IEA statutory material unavailable.",
                            synthesis_status="skipped",
                            synthesis_detail="Skipped: statutory verification required before synthesis.",
                            auditor_status="skipped",
                            auditor_detail="Skipped: no synthesis generated.",
                        ),
                        retrieval_info=RetrievalTraceInfo(
                            total_passages=0,
                            unique_cases=0,
                            semantic_status="Executed (Hybrid RPC)",
                            keyword_status="Executed (Hybrid RPC)",
                            filters_applied=dict(retrieval.get("active_filters") or {}),
                            retry_attempted=False,
                            deduplicated_passages=0,
                        ),
                        evidence_info=EvidenceTraceInfo(
                            status="insufficient",
                            explanation="The retrieved judgments did not provide enough supporting material to generate a reliable answer.",
                            retry_attempted=False,
                            proceeded_to_generation=False,
                            abstained=True,
                        ),
                        user_message=msg,
                    )
                ),
            )
        return AnalyzeResponse(
            status="no_match",
            query=retrieval["query"],
            active_filters=retrieval["active_filters"],
            no_match_message=retrieval["no_match_message"],
            suggested_relaxations=retrieval["suggested_relaxations"],
            disclaimer=RESEARCH_DISCLAIMER,
            agent_trace=sanitize_trace(
                AgentTrace(
                    sub_queries_executed=sub_queries_executed,
                    retry_fired=False,
                    coverage_status="insufficient",
                    retrieved_case_count=0,
                    verified_citation_count=0,
                    guardrail_status="abstained",
                    stages=_build_pipeline_stages(
                        guardrail_status="completed",
                        guardrail_detail="Pre-query scope and safety checks passed.",
                        resolver_status="completed",
                        resolver_detail=f"Transition context: {initial_resolver.status}.",
                        planner_status="completed",
                        planner_detail=f"Executed {len(sub_queries_executed)} sub-query.",
                        retrieval_status="completed",
                        retrieval_detail="No relevant judgments found in the available database.",
                        evidence_status="completed",
                        evidence_detail="Insufficient evidence: 0 passages retrieved.",
                        synthesis_status="skipped",
                        synthesis_detail="Skipped because no relevant judgments were retrieved.",
                        auditor_status="skipped",
                        auditor_detail="Skipped because no synthesis was generated.",
                    ),
                    retrieval_info=RetrievalTraceInfo(
                        total_passages=0,
                        unique_cases=0,
                        semantic_status="Executed (Hybrid RPC)",
                        keyword_status="Executed (Hybrid RPC)",
                        filters_applied=dict(retrieval.get("active_filters") or {}),
                        retry_attempted=False,
                        deduplicated_passages=0,
                    ),
                    evidence_info=EvidenceTraceInfo(
                        status="insufficient",
                        explanation="The retrieved judgments did not provide enough supporting material to generate a reliable answer.",
                        retry_attempted=False,
                        proceeded_to_generation=False,
                        abstained=True,
                    ),
                    user_message="No relevant judgments were found in the available database.",
                )
            ),
        )

    case_sections: list[str] = []
    for c in retrieved_results:
        ipc_val = str(c.get("ipc_sections") or "").strip()
        if ipc_val and ipc_val.lower() != "unknown":
            case_sections.append(f"IPC {ipc_val}")

    if case_sections:
        try:
            resolver_result = _get_statutory_resolver().resolve(
                sections=case_sections,
                query_text=payload.query,
            )
        except Exception:
            resolver_result = initial_resolver
    else:
        resolver_result = initial_resolver

    retry_fired = False
    retry_reason: str | None = None
    retry_count = 0
    retrieval_calls_made = len(sub_queries_executed)

    coverage = evaluate_coverage(payload.query, retrieved_results, resolver_result)
    elapsed_before_retry = time.perf_counter() - t_start
    if (
        coverage.coverage_status == "weak"
        and retry_count < MAX_RETRIEVAL_RETRIES
        and retrieval_calls_made < MAX_TOTAL_RETRIEVAL_CALLS
        and elapsed_before_retry < min(RETRY_WALL_CLOCK_BUDGET_SECONDS, REQUEST_TIMEOUT_SECONDS)
    ):
        retry_fired = True
        retry_count += 1
        retrieval_calls_made += 1
        retry_reason = coverage.reason or "weak_rrf_coverage"
        secondary_query = reformulate_query(payload.query, resolver_result)
        sub_queries_executed.append(secondary_query)
        try:
            retry_retrieval = retrieve_judgments(
                query=secondary_query,
                filters=filters,
                k=payload.k,
            )
            safe_retry = filter_verified_statutory_results(
                list(retry_retrieval.get("results") or [])
            )
            if safe_retry:
                retrieved_results = merge_passages(
                    retrieved_results,
                    safe_retry,
                    limit=payload.k,
                )
                retrieval = {
                    **retrieval,
                    "results": retrieved_results,
                    "count": len(retrieved_results),
                    "status": "low_evidence" if len(retrieved_results) < 3 else "ok",
                }
        except Exception:
            pass
        coverage = evaluate_coverage(payload.query, retrieved_results, resolver_result)

    retrieved_case_ids = {
        str(c.get("case_id", "")) for c in retrieved_results if c.get("case_id")
    }

    query_mode = classify_query_intent_mode(payload.query, resolver_result)
    has_stat_support = any(
        classify_passage_source_type(p) in {"bsa_statutory_text", "historical_iea_statutory_text"}
        and is_passage_verified(p)
        for p in retrieved_results
    )

    if coverage.coverage_status == "insufficient" or (query_mode == "pure_statutory" and not has_stat_support):
        abstain_msg = (
            "Authoritative statutory material for the requested BSA/IEA provision is currently "
            "unavailable or pending legal verification; abstaining from statutory conclusions."
            if query_mode == "pure_statutory" and not has_stat_support
            else (
                "Insufficient retrieved cases to synthesise grounded judicial reasoning. "
                "Please broaden your query or relax active metadata filters."
            )
        )
        abstain_payload = {
            "status": "abstained",
            "query": payload.query,
            "thematic_summary": None,
            "cited_cases": [],
            "statutory_notice": None,
            "retrieved_cases": retrieved_results,
            "active_filters": retrieval["active_filters"],
            "no_match_message": abstain_msg,
            "suggested_relaxations": [
                "Broaden your query terms or remove overly specific filters",
                "Try including the relevant IPC/CrPC or BNS/BNSS section number",
            ],
        }
        return finalize_response(
            abstain_payload,
            query=payload.query,
            retrieved_case_ids=retrieved_case_ids,
            resolver_result=resolver_result,
            sub_queries_executed=sub_queries_executed,
            retry_fired=retry_fired,
            retry_reason=retry_reason,
            coverage_status="insufficient" if query_mode == "pure_statutory" and not has_stat_support else coverage.coverage_status,
        )

    if (time.perf_counter() - t_start) >= REQUEST_TIMEOUT_SECONDS:
        synthesis = {
            "status": "fallback",
            "thematic_summary": None,
            "cited_cases": [],
            "statutory_notice": None,
            "fallback_reason": "REQUEST_BUDGET_EXCEEDED",
        }
    else:
        try:
            synthesis = synthesize_reasoning(payload.query, retrieval)
        except Exception as exc:
            synthesis = {
                "status": "fallback",
                "thematic_summary": None,
                "cited_cases": [],
                "statutory_notice": None,
                "fallback_reason": f"GEMINI_UNAVAILABLE:{type(exc).__name__}",
            }

    raw_payload = {
        "status": synthesis.get("status", "fallback"),
        "query": retrieval["query"],
        "thematic_summary": synthesis.get("thematic_summary"),
        "cited_cases": synthesis.get("cited_cases", []),
        "statutory_notice": synthesis.get("statutory_notice"),
        "retrieved_cases": retrieved_results,
        "active_filters": retrieval["active_filters"],
        "fallback_reason": synthesis.get("fallback_reason"),
    }
    finalized = finalize_response(
        raw_payload,
        query=payload.query,
        retrieved_case_ids=retrieved_case_ids,
        resolver_result=resolver_result,
        sub_queries_executed=sub_queries_executed,
        retry_fired=retry_fired,
        retry_reason=retry_reason,
        coverage_status=coverage.coverage_status,
    )
    if query_mode == "mixed" and not has_stat_support:
        limitation = (
            "Statutory Limitation: Verified statutory text for the referenced BSA/IEA provision is "
            "currently unavailable or pending legal verification; judicial bail reasoning below is "
            "grounded solely in retrieved judicial orders."
        )
        finalized.statutory_notice = (
            f"{finalized.statutory_notice} {limitation}".strip()
            if finalized.statutory_notice
            else limitation
        )
    return finalized


@app.post("/api/auth/login")
def auth_login_endpoint(payload: LoginRequest) -> JSONResponse:
    """Optional Supabase Auth email/password sign-in."""
    try:
        data = sign_in_with_password(payload.email, payload.password)
        return JSONResponse(status_code=200, content=data)
    except AuthError as exc:
        return JSONResponse(status_code=exc.status_code, content={"status": "error", "detail": exc.message})


@app.post("/api/auth/register")
def auth_register_endpoint(payload: LoginRequest) -> JSONResponse:
    """Register a new Supabase Auth email/password user."""
    try:
        data = register_with_password(payload.email, payload.password)
        return JSONResponse(status_code=200, content=data)
    except AuthError as exc:
        return JSONResponse(status_code=exc.status_code, content={"status": "error", "detail": exc.message})


@app.get("/api/auth/me")
def auth_me_endpoint(authorization: str | None = Header(default=None)) -> JSONResponse:
    """Verify active Supabase Auth bearer token."""
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    try:
        data = verify_access_token(token)
        return JSONResponse(status_code=200, content=data)
    except AuthError as exc:
        return JSONResponse(status_code=exc.status_code, content={"status": "error", "detail": exc.message})


@app.post("/api/auth/logout")
def auth_logout_endpoint(authorization: str | None = Header(default=None)) -> JSONResponse:
    """Sign out active Supabase Auth session."""
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    return JSONResponse(status_code=200, content=sign_out_token(token))


@app.post("/api/auth/forgot-password")
def auth_forgot_password_endpoint(payload: ForgotPasswordRequest) -> JSONResponse:
    """Send password reset email via Supabase Auth."""
    try:
        data = send_password_reset(payload.email, payload.redirect_to)
        return JSONResponse(status_code=200, content=data)
    except AuthError as exc:
        return JSONResponse(status_code=exc.status_code, content={"status": "error", "detail": exc.message})


def _require_authenticated_user(authorization: str | None) -> str:
    """Verify Supabase bearer token and return authoritative user_id (never trust body user_id)."""
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token:
        raise AuthError(401, "Authentication required.")
    user_info = verify_access_token(token)
    user_id = str(user_info.get("id") or "").strip()
    if not user_id:
        raise AuthError(401, "Invalid authentication session.")
    return user_id


def _persistence_call(authorization: str | None, fn) -> JSONResponse:
    try:
        user_id = _require_authenticated_user(authorization)
        result = fn(user_id)
        return JSONResponse(status_code=200, content=result)
    except AuthError as exc:
        return JSONResponse(status_code=exc.status_code, content={"status": "error", "detail": exc.message})
    except PersistenceError as exc:
        return JSONResponse(status_code=exc.status_code, content={"status": "error", "detail": exc.message})


@app.get("/api/saved")
def list_saved_endpoint(authorization: str | None = Header(default=None)) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"items": list_saved_research(uid)})


@app.post("/api/saved")
def create_saved_endpoint(
    payload: SaveResearchRequest,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"item": create_saved_research(uid, payload)})


@app.get("/api/saved/{saved_id}")
def get_saved_endpoint(
    saved_id: str,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"item": get_saved_research_item(uid, saved_id)})


@app.delete("/api/saved/{saved_id}")
def delete_saved_endpoint(
    saved_id: str,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: delete_saved_research_item(uid, saved_id))


@app.get("/api/history")
def list_history_endpoint(authorization: str | None = Header(default=None)) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"items": list_research_history(uid)})


@app.post("/api/history")
def create_history_endpoint(
    payload: SaveHistoryRequest,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"item": create_research_history(uid, payload)})


@app.delete("/api/history/{history_id}")
def delete_history_endpoint(
    history_id: str,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: delete_research_history_item(uid, history_id))


@app.delete("/api/history")
def clear_history_endpoint(authorization: str | None = Header(default=None)) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: clear_research_history(uid))


@app.get("/api/collections")
def list_collections_endpoint(authorization: str | None = Header(default=None)) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"items": list_collections(uid)})


@app.post("/api/collections")
def create_collection_endpoint(
    payload: CollectionCreateRequest,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: {"item": create_collection(uid, payload)})


@app.patch("/api/collections/{collection_id}")
def rename_collection_endpoint(
    collection_id: str,
    payload: CollectionRenameRequest,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(
        authorization,
        lambda uid: {"item": rename_collection(uid, collection_id, payload)},
    )


@app.delete("/api/collections/{collection_id}")
def delete_collection_endpoint(
    collection_id: str,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(authorization, lambda uid: delete_collection(uid, collection_id))


@app.post("/api/collections/{collection_id}/items")
def add_collection_item_endpoint(
    collection_id: str,
    payload: CollectionItemAddRequest,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(
        authorization,
        lambda uid: add_collection_item(uid, collection_id, payload.saved_id),
    )


@app.delete("/api/collections/{collection_id}/items/{saved_id}")
def remove_collection_item_endpoint(
    collection_id: str,
    saved_id: str,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    return _persistence_call(
        authorization,
        lambda uid: remove_collection_item(uid, collection_id, saved_id),
    )


# Mount static Next.js export (frontend/out) AFTER all /api/* and /health routes
FRONTEND_OUT_DIR = REPO_ROOT / "frontend" / "out"
FRONTEND_OUT_RESOLVED = FRONTEND_OUT_DIR.resolve()


@app.middleware("http")
async def resolve_extensionless_frontend_routes(request: Request, call_next):
    """Serve exported static HTML for extensionless frontend routes without redirecting."""
    if request.method in ("GET", "HEAD") and FRONTEND_OUT_DIR.is_dir():
        raw_path = request.url.path
        if (
            raw_path != "/"
            and not raw_path.startswith("/api/")
            and raw_path not in ("/api", "/health", "/docs", "/redoc", "/openapi.json")
        ):
            rel = raw_path.strip("/")
            if rel and "." not in Path(rel).name:
                for candidate in (
                    FRONTEND_OUT_DIR / f"{rel}.html",
                    FRONTEND_OUT_DIR / rel / "index.html",
                ):
                    resolved = candidate.resolve()
                    if resolved.is_relative_to(FRONTEND_OUT_RESOLVED) and resolved.is_file():
                        return FileResponse(resolved)
    return await call_next(request)


# Register pure-ASGI security middlewares outside BaseHTTPMiddleware so streamed
# bodies are bounded before BaseHTTPMiddleware buffering and 413/429 keep CORS headers.
app.add_middleware(RequestBodySizeLimitMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


if FRONTEND_OUT_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_OUT_DIR), html=True), name="frontend")
else:
    @app.get("/")
    def root_fallback() -> dict[str, str]:
        return {"status": "ok", "service": "VerdictReason API"}
