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
from contextlib import asynccontextmanager
from pathlib import Path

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

from src.auditor_gate import audit, build_safe_fallback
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
from src.evidence_critic.critic import filter_verified_statutory_results
from src.generator import synthesize_reasoning
from src.guardrails import RESEARCH_DISCLAIMER, validate_query
from src.query_planner import execute_query_plan, plan_queries
from src.retriever import get_cached_embedder, retrieve_judgments
from src.schemas import (
    AgentTrace,
    AnalyzeRequest,
    AnalyzeResponse,
    RetrieveRequest,
    RetrieveResponse,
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

    audited_response.agent_trace = AgentTrace(
        sub_queries_executed=sub_queries_executed if sub_queries_executed is not None else [query],
        retry_fired=retry_fired,
        retry_reason=retry_reason,
        coverage_status=coverage_status,  # type: ignore[arg-type]
        retrieved_case_count=len(audited_response.retrieved_cases),
        verified_citation_count=len(audited_response.cited_cases),
        guardrail_status=guardrail_status,  # type: ignore[arg-type]
    )

    logger.info(
        json.dumps(
            {
                "event": "auditor_gate",
                "query_hmac": _hmac_query(query),
                "audit_log": audit_log.model_dump(),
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


app = FastAPI(
    title="VerdictReason API",
    description="AI-Powered Court Reasoning Analyser for Indian Bail Jurisprudence",
    version="0.1.0",
    lifespan=lifespan,
)

_cors_origins, _cors_allow_credentials = resolve_cors_config(strict=False)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)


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

    plan = plan_queries(
        payload.query,
        statutory_resolver_result=initial_resolver,
        base_filters=filters,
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
            ).model_dump(),
        )

    if retrieval["status"] == "no_match":
        return AnalyzeResponse(
            status="no_match",
            query=retrieval["query"],
            active_filters=retrieval["active_filters"],
            no_match_message=retrieval["no_match_message"],
            suggested_relaxations=retrieval["suggested_relaxations"],
            disclaimer=RESEARCH_DISCLAIMER,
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

    if coverage.coverage_status == "insufficient":
        abstain_payload = {
            "status": "abstained",
            "query": payload.query,
            "thematic_summary": None,
            "cited_cases": [],
            "statutory_notice": None,
            "retrieved_cases": retrieved_results,
            "active_filters": retrieval["active_filters"],
            "no_match_message": (
                "Insufficient retrieved cases to synthesise grounded judicial reasoning. "
                "Please broaden your query or relax active metadata filters."
            ),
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
            coverage_status=coverage.coverage_status,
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
    return finalize_response(
        raw_payload,
        query=payload.query,
        retrieved_case_ids=retrieved_case_ids,
        resolver_result=resolver_result,
        sub_queries_executed=sub_queries_executed,
        retry_fired=retry_fired,
        retry_reason=retry_reason,
        coverage_status=coverage.coverage_status,
    )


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


if FRONTEND_OUT_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(FRONTEND_OUT_DIR), html=True), name="frontend")
else:
    @app.get("/")
    def root_fallback() -> dict[str, str]:
        return {"status": "ok", "service": "VerdictReason API"}
