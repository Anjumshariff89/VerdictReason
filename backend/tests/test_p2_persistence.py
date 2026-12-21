"""Tests for P2 Saved Research, Research History, and Collections endpoints & user isolation."""

from __future__ import annotations

from typing import Any
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

import app as app_module
from src.research_store import PersistenceError

client = TestClient(app_module.app)


class _FakeQuery:
    def __init__(self, store: dict[str, list[dict[str, Any]]], table: str) -> None:
        self.store = store
        self.table = table
        self._op = "select"
        self._filters: list[tuple[str, str, Any]] = []
        self._payload: Any = None
        self._limit: int | None = None

    def select(self, *args, **kwargs):
        self._op = "select"
        return self

    def insert(self, payload: dict[str, Any]):
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload: dict[str, Any]):
        self._op = "update"
        self._payload = payload
        return self

    def delete(self):
        self._op = "delete"
        return self

    def eq(self, col: str, val: Any):
        self._filters.append(("eq", col, val))
        return self

    def in_(self, col: str, vals: list[Any]):
        self._filters.append(("in", col, set(vals)))
        return self

    def order(self, *args, **kwargs):
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    def _matches(self, row: dict[str, Any]) -> bool:
        for op, col, val in self._filters:
            if op == "eq" and row.get(col) != val:
                return False
            if op == "in" and row.get(col) not in val:
                return False
        return True

    def execute(self):
        rows = self.store[self.table]
        if self._op == "select":
            matched = [dict(r) for r in rows if self._matches(r)]
            if self._limit is not None:
                matched = matched[: self._limit]
            return type("Resp", (), {"data": matched})()
        if self._op == "insert":
            rec = dict(self._payload)
            if self.table == "collection_items":
                for existing in rows:
                    if (
                        existing["collection_id"] == rec["collection_id"]
                        and existing["saved_id"] == rec["saved_id"]
                    ):
                        raise RuntimeError("duplicate key value violates unique constraint 23505")
            else:
                rec.setdefault("id", str(uuid4()))
            rec.setdefault("created_at", "2026-12-21T08:00:00Z")
            rows.append(rec)
            return type("Resp", (), {"data": [dict(rec)]})()
        if self._op == "update":
            updated = []
            for r in rows:
                if self._matches(r):
                    r.update(self._payload)
                    updated.append(dict(r))
            return type("Resp", (), {"data": updated})()
        if self._op == "delete":
            kept = []
            deleted = []
            for r in rows:
                if self._matches(r):
                    deleted.append(dict(r))
                else:
                    kept.append(r)
            self.store[self.table] = kept
            return type("Resp", (), {"data": deleted})()
        return type("Resp", (), {"data": []})()


class _FakeSupabaseDB:
    def __init__(self) -> None:
        self.store: dict[str, list[dict[str, Any]]] = {
            "saved_research": [],
            "research_history": [],
            "collections": [],
            "collection_items": [],
        }

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self.store, name)


def _mock_verify(token: str) -> dict[str, Any]:
    if token == "token-user-a":
        return {"id": "11111111-1111-1111-1111-111111111111", "email": "a@example.com"}
    if token == "token-user-b":
        return {"id": "22222222-2222-2222-2222-222222222222", "email": "b@example.com"}
    from src.auth import AuthError
    raise AuthError(401, "Invalid or expired session.")


def test_p2_unauthenticated_requests_rejected() -> None:
    for method, path in [
        ("GET", "/api/saved"),
        ("GET", "/api/history"),
        ("GET", "/api/collections"),
    ]:
        r = client.request(method, path)
        assert r.status_code == 401


def test_p2_saved_collections_history_and_user_isolation() -> None:
    fake_db = _FakeSupabaseDB()
    with (
        patch("app.verify_access_token", side_effect=_mock_verify),
        patch("src.research_store.get_persistence_client", return_value=fake_db),
    ):
        hdr_a = {"Authorization": "Bearer token-user-a"}
        hdr_b = {"Authorization": "Bearer token-user-b"}

        # 1. User A saves research
        r_save = client.post(
            "/api/saved",
            headers=hdr_a,
            json={
                "query": "Regular bail Section 439 CrPC",
                "filters": {"bail_outcome": "Granted"},
                "response": {"status": "ok", "retrieved_cases": []},
            },
        )
        assert r_save.status_code == 200
        saved_id = r_save.json()["item"]["id"]

        # 2. User B cannot see or delete User A's saved research
        assert client.get("/api/saved", headers=hdr_b).json()["items"] == []
        assert client.get(f"/api/saved/{saved_id}", headers=hdr_b).status_code == 404
        assert client.delete(f"/api/saved/{saved_id}", headers=hdr_b).status_code == 404

        # 3. Invalid UUID rejected with 400
        assert client.get("/api/saved/not-a-uuid", headers=hdr_a).status_code == 400

        # 4. User A creates & renames collection, adds item, duplicate rejected with 409
        r_col = client.post("/api/collections", headers=hdr_a, json={"name": "NDPS Bail Research"})
        assert r_col.status_code == 200
        col_id = r_col.json()["item"]["id"]

        r_ren = client.patch(f"/api/collections/{col_id}", headers=hdr_a, json={"name": "NDPS Orders"})
        assert r_ren.status_code == 200
        assert r_ren.json()["item"]["name"] == "NDPS Orders"

        assert client.post(f"/api/collections/{col_id}/items", headers=hdr_a, json={"saved_id": saved_id}).status_code == 200
        assert client.post(f"/api/collections/{col_id}/items", headers=hdr_a, json={"saved_id": saved_id}).status_code == 409

        # User B cannot access or mutate User A's collection
        assert client.patch(f"/api/collections/{col_id}", headers=hdr_b, json={"name": "Hijack"}).status_code == 404
        assert client.delete(f"/api/collections/{col_id}", headers=hdr_b).status_code == 404

        # Remove item & delete saved
        assert client.delete(f"/api/collections/{col_id}/items/{saved_id}", headers=hdr_a).status_code == 200
        assert client.delete(f"/api/saved/{saved_id}", headers=hdr_a).status_code == 200

        # 5. History create, isolate, delete, clear
        r_h = client.post(
            "/api/history",
            headers=hdr_a,
            json={"query": "Bail parity", "filters": {}, "result_count": 4, "status": "ok"},
        )
        assert r_h.status_code == 200
        hid = r_h.json()["item"]["id"]
        assert len(client.get("/api/history", headers=hdr_a).json()["items"]) == 1
        assert client.get("/api/history", headers=hdr_b).json()["items"] == []
        assert client.delete(f"/api/history/{hid}", headers=hdr_b).status_code == 404
        assert client.delete("/api/history", headers=hdr_a).status_code == 200
        assert client.get("/api/history", headers=hdr_a).json()["items"] == []


def test_p2_missing_tables_returns_503() -> None:
    from src.research_store import _handle_db_exception

    mapped = _handle_db_exception(RuntimeError("PGRST205 table missing"))
    assert mapped.status_code == 503

    with (
        patch("app.verify_access_token", side_effect=_mock_verify),
        patch("app.list_saved_research", side_effect=mapped),
    ):
        r = client.get("/api/saved", headers={"Authorization": "Bearer token-user-a"})
        assert r.status_code == 503
        assert "not yet deployed" in r.json()["detail"]
