"""Phase 8 API & OpenAPI/Swagger schema tests for FastAPI backend."""

from fastapi.testclient import TestClient

from app import app


def test_openapi_swagger_schema_valid() -> None:
    client = TestClient(app)
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    spec = resp.json()
    assert "/health" in spec["paths"]
    assert "/api/retrieve" in spec["paths"]
    assert "/api/analyze" in spec["paths"]

    docs_resp = client.get("/docs")
    assert docs_resp.status_code == 200


def test_analyze_rejects_empty_query_with_422() -> None:
    client = TestClient(app)
    resp = client.post("/api/analyze", json={"query": ""})
    assert resp.status_code == 422


def test_health_endpoint_returns_ok() -> None:
    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_analyze_returns_json_with_cors_on_supabase_api_error(monkeypatch, caplog) -> None:
    from postgrest.exceptions import APIError as PostgrestAPIError

    secret_token = "sb_service_role_SECRET_KEY_999"
    secret_url = "https://internal-secret-db.supabase.co/rest/v1"

    def _raise_api_error(*args, **kwargs):
        raise PostgrestAPIError(
            {"message": f"Auth failed for {secret_url} with Bearer {secret_token}"}
        )

    monkeypatch.setattr("app.retrieve_judgments", _raise_api_error)
    client = TestClient(app)
    with caplog.at_level("ERROR", logger="verdictreason.api"):
        resp = client.post(
            "/api/analyze",
            headers={"Origin": "http://localhost:3000"},
            json={"query": "What reasons do courts give when rejecting bail in narcotics cases?"},
        )
    assert resp.status_code == 503
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
    body = resp.json()
    assert body["status"] == "error"
    assert body["no_match_message"] == "Retrieval service is temporarily unavailable. Please try again shortly."
    assert secret_token not in resp.text
    assert secret_url not in resp.text
    assert secret_token not in caplog.text
    assert secret_url not in caplog.text
    assert "APIError" in caplog.text


def test_retrieve_sanitizes_exception_secrets_from_response_and_logs(monkeypatch, caplog) -> None:
    secret_key = "GEMINI_SECRET_ABC_123"
    auth_header = "Bearer super_secret_jwt_token"

    def _raise_err(*args, **kwargs):
        raise RuntimeError(f"Connection failed: {auth_header} key={secret_key}")

    monkeypatch.setattr("app.retrieve_judgments", _raise_err)
    client = TestClient(app)
    with caplog.at_level("ERROR", logger="verdictreason.api"):
        resp = client.post(
            "/api/retrieve",
            json={"query": "Bail under Section 420 IPC"},
        )
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "error"
    assert body["no_match_message"] == "Retrieval service is temporarily unavailable. Please try again shortly."
    assert secret_key not in resp.text
    assert auth_header not in resp.text
    assert secret_key not in caplog.text
    assert auth_header not in caplog.text
    assert "RuntimeError" in caplog.text
