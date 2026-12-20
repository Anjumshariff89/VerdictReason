"""Phase 2 security hardening tests: auth isolation/sanitization, HMAC, and CORS."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

import app as app_module
from src import auth as auth_module
from src.auditor_gate.gate import _hmac_sentence


# ---------------------------------------------------------------------------
# 1. Authentication Hardening Tests
# ---------------------------------------------------------------------------


def test_auth_missing_anon_key_does_not_fallback_to_service_role(monkeypatch) -> None:
    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "sb_service_role_super_secret")
    monkeypatch.setenv("SUPABASE_KEY", "sb_legacy_key")

    with pytest.raises(auth_module.AuthError) as exc_info:
        auth_module.sign_in_with_password("user@example.com", "password123")

    assert exc_info.value.status_code == 503
    assert "sb_service_role_super_secret" not in exc_info.value.message
    assert "SERVICE_ROLE" not in exc_info.value.message


def test_auth_login_sanitizes_raw_supabase_error_and_preserves_codes(monkeypatch) -> None:
    secret_url = "https://internal-auth.supabase.co/auth/v1/token"
    secret_key = "sb_anon_SECRET_999"

    class _FakeAuth:
        def sign_in_with_password(self, _creds):
            raise RuntimeError(f"Upstream error at {secret_url} with key={secret_key}")

    monkeypatch.setattr(
        auth_module,
        "_create_ephemeral_supabase_client",
        lambda: SimpleNamespace(auth=_FakeAuth()),
    )

    client = TestClient(app_module.app)
    resp = client.post(
        "/api/auth/login",
        json={"email": "user@example.com", "password": "password123"},
    )
    assert resp.status_code == 401
    assert secret_url not in resp.text
    assert secret_key not in resp.text
    assert resp.json()["detail"] == "Authentication failed. Please check your credentials and try again."


def test_auth_login_preserves_401_invalid_and_403_unconfirmed_and_200_success(monkeypatch) -> None:
    class _InvalidAuth:
        def sign_in_with_password(self, _creds):
            raise RuntimeError("Invalid login credentials")

    monkeypatch.setattr(
        auth_module,
        "_create_ephemeral_supabase_client",
        lambda: SimpleNamespace(auth=_InvalidAuth()),
    )
    client = TestClient(app_module.app)
    assert client.post("/api/auth/login", json={"email": "a@b.com", "password": "password123"}).status_code == 401

    class _UnconfirmedAuth:
        def sign_in_with_password(self, _creds):
            raise RuntimeError("Email not confirmed")

    monkeypatch.setattr(
        auth_module,
        "_create_ephemeral_supabase_client",
        lambda: SimpleNamespace(auth=_UnconfirmedAuth()),
    )
    assert client.post("/api/auth/login", json={"email": "a@b.com", "password": "password123"}).status_code == 403

    class _SuccessAuth:
        def sign_in_with_password(self, _creds):
            return SimpleNamespace(
                session=SimpleNamespace(access_token="tok_123", expires_at=9999999999),
                user=SimpleNamespace(id="uid_1", email="a@b.com"),
            )

    monkeypatch.setattr(
        auth_module,
        "_create_ephemeral_supabase_client",
        lambda: SimpleNamespace(auth=_SuccessAuth()),
    )
    ok = client.post("/api/auth/login", json={"email": "a@b.com", "password": "password123"})
    assert ok.status_code == 200
    assert ok.json()["access_token"] == "tok_123"
    assert ok.json()["user"]["email"] == "a@b.com"


def test_auth_register_and_reset_sanitize_errors_and_preserve_409(monkeypatch) -> None:
    secret_detail = "postgres://admin:supersecret@db.internal:5432/auth"

    class _FailAuth:
        def sign_up(self, _creds):
            raise RuntimeError(f"DB error: {secret_detail}")

        def reset_password_for_email(self, _email, _opts):
            raise RuntimeError(f"SMTP error: {secret_detail}")

    monkeypatch.setattr(
        auth_module,
        "_create_ephemeral_supabase_client",
        lambda: SimpleNamespace(auth=_FailAuth()),
    )
    client = TestClient(app_module.app)

    reg_resp = client.post("/api/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert reg_resp.status_code == 400
    assert secret_detail not in reg_resp.text
    assert reg_resp.json()["detail"] == "Registration failed. Please verify your details and try again."

    rst_resp = client.post("/api/auth/forgot-password", json={"email": "a@b.com"})
    assert rst_resp.status_code == 400
    assert secret_detail not in rst_resp.text
    assert rst_resp.json()["detail"] == "Could not send password reset email. Please try again later."

    class _DuplicateAuth:
        def sign_up(self, _creds):
            raise RuntimeError("User already registered")

    monkeypatch.setattr(
        auth_module,
        "_create_ephemeral_supabase_client",
        lambda: SimpleNamespace(auth=_DuplicateAuth()),
    )
    dup_resp = client.post("/api/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert dup_resp.status_code == 409


# ---------------------------------------------------------------------------
# 2. HMAC Audit Hashing Configuration Tests
# ---------------------------------------------------------------------------


def test_hmac_absent_allowed_in_development(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("AUDIT_HMAC_SECRET", raising=False)
    app_module.validate_hmac_config()
    assert app_module._hmac_query("test query") is None
    assert _hmac_sentence("test sentence") is None


@pytest.mark.parametrize("env_name", ["staging", "production"])
@pytest.mark.parametrize("bad_secret", [None, "", "   ", "too-short-secret"])
def test_hmac_required_and_non_empty_in_staging_and_production(
    monkeypatch, env_name: str, bad_secret: str | None
) -> None:
    monkeypatch.setenv("ENVIRONMENT", env_name)
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://verdictreason.example")
    if bad_secret is None:
        monkeypatch.delenv("AUDIT_HMAC_SECRET", raising=False)
    else:
        monkeypatch.setenv("AUDIT_HMAC_SECRET", bad_secret)

    with pytest.raises(RuntimeError) as exc_info:
        app_module.validate_security_config()
    if bad_secret and bad_secret.strip():
        assert bad_secret not in str(exc_info.value)


def test_hmac_deterministic_when_configured(monkeypatch) -> None:
    secret = "a" * 32
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("AUDIT_HMAC_SECRET", secret)
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://verdictreason.example")

    app_module.validate_security_config()
    h1 = app_module._hmac_query("Bail under Section 420 IPC")
    h2 = app_module._hmac_query("Bail under Section 420 IPC")
    s1 = _hmac_sentence("Based on the cases retrieved, bail was rejected.")
    s2 = _hmac_sentence("Based on the cases retrieved, bail was rejected.")
    assert h1 is not None and len(h1) == 64 and h1 == h2
    assert s1 is not None and len(s1) == 64 and s1 == s2


# ---------------------------------------------------------------------------
# 3. CORS Hardening Tests
# ---------------------------------------------------------------------------


def test_cors_local_defaults_and_comma_separated_trimming(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("ALLOWED_ORIGINS", raising=False)
    origins, allow_creds = app_module.resolve_cors_config()
    assert origins == app_module.DEFAULT_LOCAL_CORS_ORIGINS
    assert allow_creds is True

    monkeypatch.setenv(
        "ALLOWED_ORIGINS",
        " https://app.verdictreason.in , , https://staging.verdictreason.in ",
    )
    origins2, allow_creds2 = app_module.resolve_cors_config()
    assert origins2 == ["https://app.verdictreason.in", "https://staging.verdictreason.in"]
    assert allow_creds2 is True


def test_cors_never_pairs_wildcard_with_credentials_in_dev(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("ALLOWED_ORIGINS", "*")
    origins, allow_creds = app_module.resolve_cors_config()
    assert origins == ["*"]
    assert allow_creds is False


@pytest.mark.parametrize("env_name", ["staging", "production"])
@pytest.mark.parametrize("bad_origins", ["", "   ", "*", "https://a.example, *"])
def test_cors_rejects_empty_or_wildcard_in_staging_and_production(
    monkeypatch, env_name: str, bad_origins: str
) -> None:
    monkeypatch.setenv("ENVIRONMENT", env_name)
    monkeypatch.setenv("AUDIT_HMAC_SECRET", "s" * 32)
    monkeypatch.setenv("ALLOWED_ORIGINS", bad_origins)

    with pytest.raises(RuntimeError):
        app_module.validate_security_config()


def test_cors_middleware_allows_configured_and_blocks_disallowed_origin(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("ALLOWED_ORIGINS", "https://allowed.verdictreason.in")
    origins, allow_creds = app_module.resolve_cors_config()

    mini_app = FastAPI()
    mini_app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=allow_creds,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @mini_app.get("/health")
    def _health():
        return {"status": "ok"}

    client = TestClient(mini_app)
    ok_resp = client.get("/health", headers={"Origin": "https://allowed.verdictreason.in"})
    assert ok_resp.headers.get("access-control-allow-origin") == "https://allowed.verdictreason.in"
    assert ok_resp.headers.get("access-control-allow-credentials") == "true"

    bad_resp = client.get("/health", headers={"Origin": "https://evil.example"})
    assert bad_resp.headers.get("access-control-allow-origin") is None
