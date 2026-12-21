"""User-isolated Supabase persistence helpers for Saved Research, History, and Collections."""

from __future__ import annotations

import os
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field
from supabase import Client, create_client


class PersistenceError(Exception):
    """Structured persistence error with safe HTTP status code and message."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


class SaveResearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    filters: dict[str, Any] = Field(default_factory=dict)
    response: dict[str, Any]


class SaveHistoryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    filters: dict[str, Any] = Field(default_factory=dict)
    result_count: int = Field(default=0, ge=0)
    status: str = Field(..., min_length=1, max_length=40)


class CollectionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class CollectionRenameRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class CollectionItemAddRequest(BaseModel):
    saved_id: str = Field(..., min_length=1, max_length=64)


def parse_uuid(value: str, label: str = "ID") -> str:
    """Validate UUID string format and return canonical string."""
    try:
        return str(UUID(value.strip()))
    except (ValueError, AttributeError) as exc:
        raise PersistenceError(400, f"Invalid {label} format.") from exc


def get_persistence_client() -> Client:
    """Create a Supabase client for authenticated backend-mediated persistence."""
    url = os.getenv("SUPABASE_URL", "").strip()
    key = (
        os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        or os.getenv("SUPABASE_KEY", "").strip()
    )
    if not url or not key or "your-project" in url:
        raise PersistenceError(503, "Research persistence database is not configured.")
    return create_client(url, key)


def _handle_db_exception(exc: Exception) -> PersistenceError:
    msg = str(exc)
    if "PGRST205" in msg or "does not exist" in msg.lower():
        return PersistenceError(
            503,
            "Research persistence tables are not yet deployed in Supabase (run backend/sql/research_persistence_p2.sql).",
        )
    if "duplicate key" in msg.lower() or "23505" in msg:
        return PersistenceError(409, "Item already exists in this collection.")
    return PersistenceError(502, "Database operation failed. Please try again.")


def list_saved_research(user_id: str, client: Client | None = None) -> list[dict[str, Any]]:
    db = client or get_persistence_client()
    try:
        res = (
            db.table("saved_research")
            .select("id,user_id,query,filters,response,created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        return list(res.data or [])
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def create_saved_research(
    user_id: str,
    payload: SaveResearchRequest,
    client: Client | None = None,
) -> dict[str, Any]:
    db = client or get_persistence_client()
    try:
        res = (
            db.table("saved_research")
            .insert(
                {
                    "user_id": user_id,
                    "query": payload.query.strip(),
                    "filters": payload.filters,
                    "response": payload.response,
                }
            )
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(502, "Failed to save research record.")
        return rows[0]
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def get_saved_research_item(
    user_id: str,
    saved_id: str,
    client: Client | None = None,
) -> dict[str, Any]:
    canonical_id = parse_uuid(saved_id, "saved_id")
    db = client or get_persistence_client()
    try:
        res = (
            db.table("saved_research")
            .select("id,user_id,query,filters,response,created_at")
            .eq("id", canonical_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(404, "Saved research item not found.")
        return rows[0]
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def delete_saved_research_item(
    user_id: str,
    saved_id: str,
    client: Client | None = None,
) -> dict[str, str]:
    canonical_id = parse_uuid(saved_id, "saved_id")
    db = client or get_persistence_client()
    try:
        res = (
            db.table("saved_research")
            .delete()
            .eq("id", canonical_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(404, "Saved research item not found.")
        return {"status": "deleted", "id": canonical_id}
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def list_research_history(user_id: str, client: Client | None = None) -> list[dict[str, Any]]:
    db = client or get_persistence_client()
    try:
        res = (
            db.table("research_history")
            .select("id,user_id,query,filters,result_count,status,created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(50)
            .execute()
        )
        return list(res.data or [])
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def create_research_history(
    user_id: str,
    payload: SaveHistoryRequest,
    client: Client | None = None,
) -> dict[str, Any]:
    db = client or get_persistence_client()
    try:
        res = (
            db.table("research_history")
            .insert(
                {
                    "user_id": user_id,
                    "query": payload.query.strip(),
                    "filters": payload.filters,
                    "result_count": payload.result_count,
                    "status": payload.status.strip(),
                }
            )
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(502, "Failed to record history entry.")
        return rows[0]
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def delete_research_history_item(
    user_id: str,
    history_id: str,
    client: Client | None = None,
) -> dict[str, str]:
    canonical_id = parse_uuid(history_id, "history_id")
    db = client or get_persistence_client()
    try:
        res = (
            db.table("research_history")
            .delete()
            .eq("id", canonical_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(404, "History entry not found.")
        return {"status": "deleted", "id": canonical_id}
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def clear_research_history(user_id: str, client: Client | None = None) -> dict[str, str]:
    db = client or get_persistence_client()
    try:
        db.table("research_history").delete().eq("user_id", user_id).execute()
        return {"status": "cleared"}
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def list_collections(user_id: str, client: Client | None = None) -> list[dict[str, Any]]:
    db = client or get_persistence_client()
    try:
        cols_res = (
            db.table("collections")
            .select("id,user_id,name,created_at")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )
        cols = list(cols_res.data or [])
        if not cols:
            return []
        col_ids = [c["id"] for c in cols]
        items_res = (
            db.table("collection_items")
            .select("collection_id,saved_id,created_at")
            .in_("collection_id", col_ids)
            .execute()
        )
        by_col: dict[str, list[str]] = {cid: [] for cid in col_ids}
        for it in list(items_res.data or []):
            cid = it.get("collection_id")
            sid = it.get("saved_id")
            if cid in by_col and sid:
                by_col[cid].append(sid)
        for c in cols:
            c["saved_ids"] = by_col.get(c["id"], [])
        return cols
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def create_collection(
    user_id: str,
    payload: CollectionCreateRequest,
    client: Client | None = None,
) -> dict[str, Any]:
    name = payload.name.strip()
    if not name:
        raise PersistenceError(400, "Collection name must not be empty.")
    db = client or get_persistence_client()
    try:
        res = (
            db.table("collections")
            .insert({"user_id": user_id, "name": name})
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(502, "Failed to create collection.")
        row = rows[0]
        row["saved_ids"] = []
        return row
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def rename_collection(
    user_id: str,
    collection_id: str,
    payload: CollectionRenameRequest,
    client: Client | None = None,
) -> dict[str, Any]:
    canonical_id = parse_uuid(collection_id, "collection_id")
    name = payload.name.strip()
    if not name:
        raise PersistenceError(400, "Collection name must not be empty.")
    db = client or get_persistence_client()
    try:
        res = (
            db.table("collections")
            .update({"name": name})
            .eq("id", canonical_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(404, "Collection not found.")
        return rows[0]
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def delete_collection(
    user_id: str,
    collection_id: str,
    client: Client | None = None,
) -> dict[str, str]:
    canonical_id = parse_uuid(collection_id, "collection_id")
    db = client or get_persistence_client()
    try:
        res = (
            db.table("collections")
            .delete()
            .eq("id", canonical_id)
            .eq("user_id", user_id)
            .execute()
        )
        rows = list(res.data or [])
        if not rows:
            raise PersistenceError(404, "Collection not found.")
        return {"status": "deleted", "id": canonical_id}
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def add_collection_item(
    user_id: str,
    collection_id: str,
    saved_id: str,
    client: Client | None = None,
) -> dict[str, str]:
    canonical_col = parse_uuid(collection_id, "collection_id")
    canonical_saved = parse_uuid(saved_id, "saved_id")
    db = client or get_persistence_client()
    try:
        col_check = (
            db.table("collections")
            .select("id")
            .eq("id", canonical_col)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        if not list(col_check.data or []):
            raise PersistenceError(404, "Collection not found.")

        saved_check = (
            db.table("saved_research")
            .select("id")
            .eq("id", canonical_saved)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        if not list(saved_check.data or []):
            raise PersistenceError(404, "Saved research item not found.")

        db.table("collection_items").insert(
            {"collection_id": canonical_col, "saved_id": canonical_saved}
        ).execute()
        return {"status": "added", "collection_id": canonical_col, "saved_id": canonical_saved}
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc


def remove_collection_item(
    user_id: str,
    collection_id: str,
    saved_id: str,
    client: Client | None = None,
) -> dict[str, str]:
    canonical_col = parse_uuid(collection_id, "collection_id")
    canonical_saved = parse_uuid(saved_id, "saved_id")
    db = client or get_persistence_client()
    try:
        col_check = (
            db.table("collections")
            .select("id")
            .eq("id", canonical_col)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )
        if not list(col_check.data or []):
            raise PersistenceError(404, "Collection not found.")
        res = (
            db.table("collection_items")
            .delete()
            .eq("collection_id", canonical_col)
            .eq("saved_id", canonical_saved)
            .execute()
        )
        if not list(res.data or []):
            raise PersistenceError(404, "Item not found in this collection.")
        return {"status": "removed", "collection_id": canonical_col, "saved_id": canonical_saved}
    except PersistenceError:
        raise
    except Exception as exc:
        raise _handle_db_exception(exc) from exc
