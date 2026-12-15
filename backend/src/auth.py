"""Supabase Auth proxy helpers for optional VerdictReason user sign-in."""

from __future__ import annotations

import os
from typing import Any

from pydantic import BaseModel, Field
from supabase import Client, create_client


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=6, max_length=256)
    remember_me: bool = False


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    redirect_to: str | None = None


class AuthError(Exception):
    """Structured auth exception carrying an HTTP status code."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


def _create_ephemeral_supabase_client() -> Client:
    """Create a fresh Supabase client so per-user auth never mutates shared retrieval client."""
    url = os.getenv("SUPABASE_URL", "").strip()
    key = (
        os.getenv("SUPABASE_ANON_KEY", "").strip()
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.getenv("SUPABASE_KEY", "").strip()
    )
    if not url or "your-project" in url or not key or "your_supabase" in key:
        raise AuthError(
            503,
            "Authentication service is not configured. Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY.",
        )
    return create_client(url, key)


def sign_in_with_password(email: str, password: str) -> dict[str, Any]:
    """Authenticate a user against Supabase Auth with email and password."""
    client = _create_ephemeral_supabase_client()
    try:
        res = client.auth.sign_in_with_password(
            {"email": email.strip(), "password": password}
        )
    except Exception as exc:
        msg = str(exc)
        lowered = msg.lower()
        if "invalid login credentials" in lowered or "invalid_credentials" in lowered:
            raise AuthError(401, "Invalid email address or password.") from exc
        if "email not confirmed" in lowered:
            raise AuthError(403, "Please confirm your email address before signing in.") from exc
        raise AuthError(401, f"Authentication failed: {msg}") from exc

    if not res.session or not res.user:
        raise AuthError(401, "Invalid email address or password.")

    return {
        "status": "ok",
        "access_token": res.session.access_token,
        "token_type": "bearer",
        "expires_at": res.session.expires_at,
        "user": {
            "id": res.user.id,
            "email": res.user.email,
        },
    }


def register_with_password(email: str, password: str) -> dict[str, Any]:
    """Register a new user in Supabase Auth with email and password."""
    client = _create_ephemeral_supabase_client()
    try:
        res = client.auth.sign_up(
            {"email": email.strip(), "password": password}
        )
    except Exception as exc:
        msg = str(exc)
        lowered = msg.lower()
        if "already registered" in lowered or "already exists" in lowered:
            raise AuthError(409, "An account with this email already exists.") from exc
        raise AuthError(400, f"Registration failed: {msg}") from exc

    if not res.user:
        raise AuthError(400, "Could not create account.")

    if res.session:
        return {
            "status": "ok",
            "requires_email_confirmation": False,
            "access_token": res.session.access_token,
            "token_type": "bearer",
            "expires_at": res.session.expires_at,
            "user": {
                "id": res.user.id,
                "email": res.user.email,
            },
        }

    return {
        "status": "ok",
        "requires_email_confirmation": True,
        "message": "Account created. Please check your email to confirm your address before signing in.",
        "user": {
            "id": res.user.id,
            "email": res.user.email,
        },
    }


def verify_access_token(access_token: str) -> dict[str, Any]:
    """Verify a Supabase Auth bearer JWT and return the active user."""
    token = access_token.strip()
    if not token:
        raise AuthError(401, "Missing authentication token.")
    client = _create_ephemeral_supabase_client()
    try:
        res = client.auth.get_user(token)
    except Exception as exc:
        raise AuthError(401, "Session is invalid or has expired.") from exc

    if not res or not res.user:
        raise AuthError(401, "Session is invalid or has expired.")

    return {
        "status": "ok",
        "user": {
            "id": res.user.id,
            "email": res.user.email,
        },
    }


def sign_out_token(access_token: str | None) -> dict[str, str]:
    """Best-effort sign-out with Supabase Auth."""
    if access_token and access_token.strip():
        try:
            client = _create_ephemeral_supabase_client()
            client.auth.admin.sign_out(access_token.strip())
        except Exception:
            # Stateless client cleanup still succeeds even if token already expired
            pass
    return {"status": "ok", "message": "Signed out."}


def send_password_reset(email: str, redirect_to: str | None = None) -> dict[str, str]:
    """Trigger a real Supabase Auth password-reset email."""
    client = _create_ephemeral_supabase_client()
    try:
        options = {"redirect_to": redirect_to} if redirect_to else {}
        client.auth.reset_password_for_email(email.strip(), options)
    except Exception as exc:
        raise AuthError(400, f"Could not send password reset email: {exc}") from exc

    return {
        "status": "ok",
        "message": "If an account exists for that email, a password reset link has been sent.",
    }
