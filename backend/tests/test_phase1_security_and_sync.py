"""Tests for Phase 1 rate limiting, request-size limits, AgentTrace sanitization, and release sync."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import app as backend_app
from scripts import check_release_sync
from src.auditor_gate import sanitize_trace
from src.schemas import AgentTrace


def test_rate_limiting_and_trusted_proxy_headers(monkeypatch) -> None:
    backend_app.reset_rate_limiter()
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "2")
    monkeypatch.setenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    monkeypatch.setenv("TRUSTED_PROXY_IPS", "")

    client = TestClient(backend_app.app)
    valid_ret = {
        "status": "ok",
        "query": "bail parity",
        "active_filters": {},
        "count": 0,
        "results": [],
        "no_match_message": None,
        "suggested_relaxations": [],
    }

    with patch("app.retrieve_judgments", return_value=valid_ret):
        # First 2 requests succeed
        assert client.post("/api/retrieve", json={"query": "bail parity", "k": 3}).status_code == 200
        assert client.post("/api/retrieve", json={"query": "bail parity", "k": 3}).status_code == 200

        # Spoofed X-Forwarded-For from untrusted peer cannot bypass limit
        r3 = client.post(
            "/api/retrieve",
            json={"query": "bail parity", "k": 3},
            headers={"X-Forwarded-For": "203.0.113.99"},
        )
        assert r3.status_code == 429
        assert "Retry-After" in r3.headers
        assert r3.json()["status"] == "error"
        assert "deque" not in r3.text.lower()

        # When peer ('testclient') IS in TRUSTED_PROXY_IPS, distinct XFF IPs are tracked independently
        backend_app.reset_rate_limiter()
        monkeypatch.setenv("TRUSTED_PROXY_IPS", "testclient")
        assert (
            client.post(
                "/api/retrieve",
                json={"query": "bail parity", "k": 3},
                headers={"X-Forwarded-For": "198.51.100.1"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                "/api/retrieve",
                json={"query": "bail parity", "k": 3},
                headers={"X-Forwarded-For": "198.51.100.2"},
            ).status_code
            == 200
        )
    backend_app.reset_rate_limiter()


def test_request_body_size_limits_content_length_and_streamed(monkeypatch) -> None:
    backend_app.reset_rate_limiter()
    monkeypatch.setenv("MAX_REQUEST_BODY_BYTES", "120")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "50")
    client = TestClient(backend_app.app)

    # 1. Oversized Content-Length header rejected with 413
    oversized = {"query": "x" * 200, "k": 3}
    r_big = client.post("/api/retrieve", json=oversized)
    assert r_big.status_code == 413
    assert r_big.json() == {"status": "error", "detail": "Request payload exceeds maximum allowed size."}

    # 2. Oversized streamed/chunked body without Content-Length also rejected with 413
    def _chunk_gen():
        yield b'{"query": "'
        yield b"y" * 150
        yield b'", "k": 3}'

    r_stream = client.post(
        "/api/analyze",
        content=_chunk_gen(),
        headers={"Content-Type": "application/json"},
    )
    assert r_stream.status_code == 413
    assert r_stream.json()["status"] == "error"

    # 3. Valid small request continues working
    with patch(
        "app.retrieve_judgments",
        return_value={"status": "ok", "query": "bail", "active_filters": {}, "count": 0, "results": []},
    ):
        r_ok = client.post("/api/retrieve", json={"query": "bail", "k": 3})
        assert r_ok.status_code == 200
    backend_app.reset_rate_limiter()


def test_sanitize_trace_redacts_secrets_and_preserves_allowlisted_ids() -> None:
    sha = "554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5"
    original = {
        "case_id": "CASE_001",
        "chunk_id": "chunk_001",
        "removed_citations": ["REDACTED_1"],
        "event_type": "auditor_gate",
        "timestamp": "2026-12-20T19:24:00Z",
        "sha256": sha,
        "retrieved_case_count": 3,
        "access_token": "secret-access-token-123",
        "authorization": "Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.sigvalue123",
        "raw_sql": "SELECT * FROM bail_judgment_chunks WHERE id = 1",
        "nested": {
            "api_key": "AIzaSyFakeSecretKeyValue1234567890",
            "password": "super_secret_password",
            "err": RuntimeError("db password=leaked_pw at host"),
            "case_id": "CASE_NESTED",
        },
        "list_items": [
            "Bearer my_secret_bearer_token_abc",
            "Traceback (most recent call last):\n  File \"app.py\", line 10",
        ],
    }

    sanitized = sanitize_trace(original)

    # Original dict not mutated
    assert original["access_token"] == "secret-access-token-123"

    # Allowlisted fields & SHA-256 preserved
    assert sanitized["case_id"] == "CASE_001"
    assert sanitized["chunk_id"] == "chunk_001"
    assert sanitized["removed_citations"] == ["REDACTED_1"]
    assert sanitized["event_type"] == "auditor_gate"
    assert sanitized["sha256"] == sha
    assert sanitized["retrieved_case_count"] == 3
    assert sanitized["nested"]["case_id"] == "CASE_NESTED"

    # Sensitive fields & exception details redacted
    serialized = json.dumps(sanitized)
    for secret in ("secret-access-token-123", "eyJhbGci", "AIzaSyFake", "super_secret_password", "leaked_pw", "my_secret_bearer_token_abc", "SELECT * FROM"):
        assert secret not in serialized
    assert sanitized["nested"]["err"] == "[REDACTED_EXCEPTION:RuntimeError]"

    # AgentTrace model sanitization works cleanly
    trace = AgentTrace(
        sub_queries_executed=["bail Bearer secret_tok_999999"],
        retry_fired=True,
        retry_reason="password=badpass",
        coverage_status="weak",
        retrieved_case_count=1,
        verified_citation_count=1,
        guardrail_status="redacted",
    )
    clean_trace = sanitize_trace(trace)
    assert isinstance(clean_trace, AgentTrace)
    assert "secret_tok_999999" not in clean_trace.sub_queries_executed[0]
    assert "badpass" not in (clean_trace.retry_reason or "")


def test_release_sync_detects_stale_counts_and_hash_mismatches(tmp_path: Path) -> None:
    # Build synthetic repo in tmp_path without touching real protected files
    for rel, expected_hash in check_release_sync.BASELINE_SHA256.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        # Write dummy content for mismatch test, or mock verify for count test
        p.write_bytes(b"synthetic")

    (tmp_path / "README.md").write_text("Backend tests: 161 passed.\n", encoding="utf-8")
    report = tmp_path / "docs" / "VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("Total: 161 passed, 0 failed.\n", encoding="utf-8")

    counts_file = tmp_path / "counts.json"
    counts_file.write_text(json.dumps({"total": 168, "passed": 168, "failed": 0, "skipped": 0}), encoding="utf-8")

    code, errors = check_release_sync.run_check(repo_root=tmp_path, counts_file=counts_file)
    assert code == 1
    assert any("SHA256_MISMATCH" in e for e in errors)
    assert any("STALE_TEST_COUNT: README.md:1" in e for e in errors)
    assert any("STALE_TEST_COUNT: docs/VERDICTREASON_FINAL_PROJECT_COMPLETION_REPORT.md:1" in e for e in errors)

    # When hashes match (patched baseline) and counts match, exit code is 0
    synthetic_hashes = {
        rel: hashlib.sha256((tmp_path / rel).read_bytes()).hexdigest()
        for rel in check_release_sync.BASELINE_SHA256
    }
    (tmp_path / "README.md").write_text("Backend tests: 168 passed.\n", encoding="utf-8")
    report.write_text("Total: 168 passed, 0 failed.\n", encoding="utf-8")
    with patch.dict(check_release_sync.BASELINE_SHA256, synthetic_hashes, clear=True):
        ok_code, ok_errors = check_release_sync.run_check(repo_root=tmp_path, counts_file=counts_file)
        assert ok_code == 0
        assert ok_errors == []
