"""Tests for P3 exclusion, hard runtime budgets, timeouts, and lean hosting safeguards."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient

import app as app_module
from src.constants import (
    DB_QUERY_TIMEOUT_SECONDS,
    LLM_TIMEOUT_SECONDS,
    MAX_INITIAL_SUBQUERIES,
    MAX_RETRIEVAL_RETRIES,
    MAX_TOTAL_RETRIEVAL_CALLS,
    REQUEST_TIMEOUT_SECONDS,
)
from src.generator import get_gemini_client, synthesize_reasoning
from src.retriever import get_cached_supabase


def test_budget_constants_match_lean_ceilings() -> None:
    assert MAX_INITIAL_SUBQUERIES == 3
    assert MAX_RETRIEVAL_RETRIES == 1
    assert MAX_TOTAL_RETRIEVAL_CALLS == 4
    assert LLM_TIMEOUT_SECONDS == 15
    assert DB_QUERY_TIMEOUT_SECONDS == 5
    assert REQUEST_TIMEOUT_SECONDS == 25


def test_gemini_timeout_does_not_retry_and_returns_fallback() -> None:
    calls = {"n": 0}

    def _timeout_generate(**kwargs: Any) -> Any:
        calls["n"] += 1
        raise TimeoutError("Gemini request timed out after 15s")

    fake_client = SimpleNamespace(models=SimpleNamespace(generate_content=_timeout_generate))
    res = synthesize_reasoning(
        "Bail under Section 420 IPC",
        {
            "status": "ok",
            "results": [
                {
                    "case_id": "c1",
                    "case_title": "A vs State",
                    "court": "Delhi High Court",
                    "date": "2023-05-10",
                    "ipc_sections": "420",
                    "chunk_text": "Bail rejected.",
                }
            ],
        },
        client=fake_client,
    )
    assert calls["n"] == 1  # Timeout must NOT trigger repeated Gemini generation
    assert res["status"] == "fallback"


def test_gemini_client_sets_15s_http_timeout(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    class _FakeClient:
        def __init__(self, api_key: str, http_options: Any = None) -> None:
            captured["has_key"] = bool(api_key)
            captured["timeout_ms"] = getattr(http_options, "timeout", None)

    monkeypatch.setenv("GEMINI_API_KEY", "test-dummy-key")
    monkeypatch.setattr("src.generator.genai.Client", _FakeClient)
    get_gemini_client()
    assert captured["has_key"] is True
    assert captured["timeout_ms"] == 15000


def test_supabase_client_sets_5s_timeout_and_disables_retry(monkeypatch: Any) -> None:
    captured: dict[str, Any] = {}

    def _fake_create_client(url: str, key: str, options: Any = None) -> str:
        captured["timeout"] = getattr(options, "postgrest_client_timeout", None)
        captured["retry"] = getattr(options, "postgrest_client_retry", None)
        return "fake-client"

    get_cached_supabase.cache_clear()
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "dummy-service-key")
    monkeypatch.setattr("src.retriever.create_client", _fake_create_client)
    try:
        client = get_cached_supabase()
        assert client == "fake-client"
        assert captured["timeout"] == 5
        assert captured["retry"] is False
    finally:
        get_cached_supabase.cache_clear()


def test_database_timeout_returns_controlled_503_without_secrets(monkeypatch: Any) -> None:
    def _timeout_retrieve(*args: Any, **kwargs: Any) -> dict[str, Any]:
        raise TimeoutError("PostgREST query exceeded 5s")

    monkeypatch.setattr("app.retrieve_judgments", _timeout_retrieve)
    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "Bail under Section 420 IPC"})
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "error"
    assert "Traceback" not in resp.text
    assert "SUPABASE_SERVICE_ROLE_KEY" not in body["no_match_message"]


def test_overall_request_budget_skips_gemini_when_exhausted(monkeypatch: Any) -> None:
    clock = [0.0]
    synth_calls: list[int] = []

    monkeypatch.setattr("app.time.perf_counter", lambda: clock[0])

    def _slow_retrieve(query: str, filters: Any = None, k: int = 6) -> dict[str, Any]:
        clock[0] += 26.0  # Exceeds REQUEST_TIMEOUT_SECONDS (25s)
        return {
            "status": "ok",
            "query": query,
            "active_filters": {},
            "count": 2,
            "results": [
                {
                    "case_id": "c1",
                    "case_title": "A vs State",
                    "court": "Delhi High Court",
                    "date": "2023-05-10",
                    "ipc_sections": "420",
                    "chunk_text": "Bail under Section 420 IPC rejected.",
                    "rrf_score": 0.03,
                },
                {
                    "case_id": "c2",
                    "case_title": "B vs State",
                    "court": "Supreme Court of India",
                    "date": "2024-01-10",
                    "ipc_sections": "420",
                    "chunk_text": "Bail under Section 420 IPC granted.",
                    "rrf_score": 0.025,
                },
            ],
            "no_match_message": None,
            "suggested_relaxations": [],
        }

    def _should_not_run(*args: Any, **kwargs: Any) -> dict[str, Any]:
        synth_calls.append(1)
        return {}

    monkeypatch.setattr("app.retrieve_judgments", _slow_retrieve)
    monkeypatch.setattr("app.synthesize_reasoning", _should_not_run)

    client = TestClient(app_module.app)
    resp = client.post("/api/analyze", json={"query": "Bail under Section 420 IPC"})
    assert resp.status_code == 200
    assert len(synth_calls) == 0
    body = resp.json()
    assert body["status"] == "fallback"
    assert body["fallback_reason"] == "REQUEST_BUDGET_EXCEEDED"
    assert body["agent_trace"]["guardrail_status"] == "fallback"


def test_no_browsing_or_scraping_dependencies_loaded() -> None:
    forbidden = {"playwright", "selenium", "bs4", "beautifulsoup4", "scrapy", "puppeteer"}
    loaded = {name.split(".")[0].lower() for name in sys.modules}
    assert forbidden.isdisjoint(loaded)


def test_fastembed_singleton_reused_concurrently() -> None:
    import concurrent.futures
    from src.retriever import get_cached_embedder

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        instances = list(pool.map(lambda _: get_cached_embedder(threads=1), range(4)))
    assert all(inst is instances[0] for inst in instances)
