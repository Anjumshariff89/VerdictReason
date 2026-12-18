"""VerdictReason FastAPI backend entrypoint."""

from __future__ import annotations

import sys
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
from src.generator import synthesize_reasoning
from src.guardrails import RESEARCH_DISCLAIMER, validate_query, validate_response
from src.retriever import get_cached_embedder, retrieve_judgments
from src.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    RetrieveRequest,
    RetrieveResponse,
)

load_dotenv(BACKEND_DIR / ".env")
load_dotenv(REPO_ROOT / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the FastEmbed singleton once at startup."""
    try:
        get_cached_embedder(threads=1)
    except Exception:
        traceback.print_exc()
    yield


app = FastAPI(
    title="VerdictReason API",
    description="AI-Powered Court Reasoning Analyser for Indian Bail Jurisprudence",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return structured JSON on unexpected errors so CORSMiddleware headers stay intact."""
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "detail": f"{type(exc).__name__}: {exc}",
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
        return RetrieveResponse(**result)
    except (ValueError, PostgrestAPIError, Exception) as exc:
        traceback.print_exc()
        return JSONResponse(
            status_code=503,
            content={
                "status": "error",
                "query": payload.query,
                "active_filters": filters or {},
                "count": 0,
                "results": [],
                "no_match_message": f"Retrieval error ({type(exc).__name__}): {exc}",
                "suggested_relaxations": [
                    "Check Render logs for traceback and verify SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY."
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

    filters = payload.filters.model_dump(exclude_none=True) if payload.filters else None
    try:
        retrieval = retrieve_judgments(query=payload.query, filters=filters, k=payload.k)
    except (ValueError, PostgrestAPIError, Exception) as exc:
        traceback.print_exc()
        return JSONResponse(
            status_code=503,
            content=AnalyzeResponse(
                status="error",
                query=payload.query,
                active_filters=filters or {},
                no_match_message=f"Supabase/retrieval error ({type(exc).__name__}): {exc}",
                suggested_relaxations=[
                    "Verify SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, and FastEmbed cache_dir."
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

    synthesis = synthesize_reasoning(payload.query, retrieval)
    post = validate_response(synthesis.get("thematic_summary"), retrieval["results"])

    return AnalyzeResponse(
        status=synthesis["status"],
        query=retrieval["query"],
        thematic_summary=post["thematic_summary"],
        cited_cases=[
            c for c in synthesis.get("cited_cases", [])
            if c not in post["removed_citations"]
        ],
        statutory_notice=post["statutory_notice"],
        retrieved_cases=retrieval["results"],
        active_filters=retrieval["active_filters"],
        fallback_reason=synthesis.get("fallback_reason"),
        guardrail_audit={
            "removed_citations": post["removed_citations"],
            "statistical_sanitized": post["statistical_sanitized"],
            "judge_commentary_suppressed": post["judge_commentary_suppressed"],
        },
        disclaimer=post["disclaimer"],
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
