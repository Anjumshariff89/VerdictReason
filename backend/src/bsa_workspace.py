"""Phase 3D.4: Hardened Offline BSA Human Legal Review Workspace & Progress Dashboard.

Strictly offline reviewer tooling (no unauthenticated web/API exposure). Wraps
`src.bsa_review` (`HumanReviewRecord`, `DiscrepancyRecord`, `transition_review_status`,
`resolve_discrepancy`) so every decision is fail-closed validated, logged to a
tamper-evident SHA-256 hash-chained audit trail, and saved atomically with
cross-process file locking. Never modifies original PDF/corpus/baseline files.
"""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from typing import Any, Iterator

from src.bsa_review import (
    DiscrepancyCategory,
    DiscrepancyRecord,
    HumanReviewRecord,
    ReviewWorkflowStatus,
    resolve_discrepancy,
    transition_review_status,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_WORKSPACE_PATH = (
    _REPO_ROOT / "backend" / "data" / "processed" / "bsa_offline" / "BSA_PHASE_3C_5_REVIEW_WORKSPACE.json"
)
DEFAULT_CHUNKS_PATH = (
    _REPO_ROOT / "backend" / "data" / "processed" / "bsa_offline" / "bsa_2023_act47__as_on_2025-10-06.chunks.jsonl"
)
_GENESIS_HASH = "0" * 64


def _compute_audit_event_hash(event_body: dict[str, Any], prev_hash: str) -> str:
    canonical = json.dumps(
        {"prev_hash": prev_hash, "event": event_body},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def verify_audit_trail(workspace: dict[str, Any]) -> None:
    """Verify SHA-256 hash chain on audit_trail (detects modification, deletion, or reordering)."""
    trail = workspace.get("audit_trail", [])
    if not isinstance(trail, list):
        raise ValueError("Audit trail integrity check failed: audit_trail must be a list")
    expected_prev = _GENESIS_HASH
    for idx, event in enumerate(trail, start=1):
        if not isinstance(event, dict):
            raise ValueError(f"Audit trail integrity check failed: event {idx} is not an object")
        if event.get("seq") != idx:
            raise ValueError(
                f"Audit trail integrity check failed: expected seq={idx}, got {event.get('seq')!r}"
            )
        if event.get("prev_hash") != expected_prev:
            raise ValueError(
                f"Audit trail integrity check failed: prev_hash mismatch at seq={idx}"
            )
        stored_hash = event.get("event_hash")
        body = {k: v for k, v in event.items() if k not in {"prev_hash", "event_hash"}}
        recomputed = _compute_audit_event_hash(body, expected_prev)
        if stored_hash != recomputed:
            raise ValueError(
                f"Audit trail integrity check failed: event_hash mismatch at seq={idx}"
            )
        expected_prev = stored_hash


def _append_audit_event(workspace: dict[str, Any], event_fields: dict[str, Any]) -> None:
    verify_audit_trail(workspace)
    trail = workspace.setdefault("audit_trail", [])
    prev_hash = trail[-1]["event_hash"] if trail else _GENESIS_HASH
    body = {"seq": len(trail) + 1, **event_fields}
    event_hash = _compute_audit_event_hash(body, prev_hash)
    trail.append({**body, "prev_hash": prev_hash, "event_hash": event_hash})


@contextmanager
def _cross_process_lock(target_path: Path, timeout_seconds: float = 5.0) -> Iterator[None]:
    lock_path = target_path.with_suffix(target_path.suffix + ".lock")
    deadline = time.monotonic() + timeout_seconds
    fd: int | None = None
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
            os.write(fd, f"{os.getpid()}\n".encode("ascii"))
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Could not acquire workspace lock: {lock_path}")
            time.sleep(0.02)
    try:
        yield
    finally:
        if fd is not None:
            os.close(fd)
        try:
            lock_path.unlink(missing_ok=True)
        except OSError:
            pass


def save_workspace_session(
    workspace: dict[str, Any],
    output_path: Path,
    *,
    expected_prev_event_count: int | None = None,
    lock_timeout_seconds: float = 5.0,
) -> Path:
    """Atomically save a reviewed workspace session with cross-process lock & tamper check."""
    resolved_out = output_path.resolve()
    if resolved_out in {DEFAULT_WORKSPACE_PATH.resolve(), DEFAULT_CHUNKS_PATH.resolve()}:
        raise ValueError(f"Refusing to overwrite protected baseline file: {resolved_out}")

    verify_audit_trail(workspace)
    resolved_out.parent.mkdir(parents=True, exist_ok=True)

    with _cross_process_lock(resolved_out, timeout_seconds=lock_timeout_seconds):
        if expected_prev_event_count is not None and resolved_out.is_file():
            existing = json.loads(resolved_out.read_text(encoding="utf-8"))
            existing_count = len(existing.get("audit_trail", []))
            if existing_count != expected_prev_event_count:
                raise RuntimeError(
                    f"Concurrent session update detected: expected {expected_prev_event_count} "
                    f"audit events, found {existing_count}"
                )

        payload = json.dumps(workspace, indent=2, ensure_ascii=False) + "\n"
        tmp_fd, tmp_name = tempfile.mkstemp(
            dir=str(resolved_out.parent),
            prefix=f".{resolved_out.stem}.",
            suffix=".tmp",
        )
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            os.replace(str(tmp_path), str(resolved_out))
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise
    return resolved_out


def load_workspace(workspace_path: Path = DEFAULT_WORKSPACE_PATH) -> dict[str, Any]:
    """Load a BSA review workspace JSON payload."""
    return json.loads(workspace_path.read_text(encoding="utf-8"))


def load_chunks_index(chunks_path: Path = DEFAULT_CHUNKS_PATH) -> dict[str, dict[str, Any]]:
    """Load offline BSA chunks indexed by chunk_id (read-only)."""
    out: dict[str, dict[str, Any]] = {}
    for line in chunks_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            out[obj["chunk_id"]] = obj
    return out


def get_progress_dashboard(workspace: dict[str, Any]) -> dict[str, Any]:
    """Compute live review-progress dashboard counts from workspace entries."""
    entries = workspace.get("entries", [])
    total = len(entries)
    pending = 0
    in_review = 0
    approved = 0
    rejected = 0
    discrepancies = 0
    currency_unconfirmed = 0

    for entry in entries:
        status = entry["reviewer_decision"]["persisted_enum_status"]
        if status == "pending_review":
            pending += 1
        elif status == "in_review":
            in_review += 1
        elif status == "human_verified":
            approved += 1
        elif status == "rejected":
            rejected += 1
        elif status in {"discrepancy_found", "awaiting_legal_confirmation"}:
            discrepancies += 1

        if entry.get("currency_status") == "currency_unconfirmed":
            currency_unconfirmed += 1

    seen_disc_ids: set[str] = set()
    unresolved_discrepancies = 0

    sec143_pkg = workspace.get("section_143_package", {})
    sec143_disc = sec143_pkg.get("discrepancy_record")
    if isinstance(sec143_disc, dict) and sec143_disc.get("discrepancy_id"):
        did = sec143_disc["discrepancy_id"]
        seen_disc_ids.add(did)
        if not (sec143_disc.get("resolved") is True and sec143_disc.get("status") == "resolved"):
            unresolved_discrepancies += 1

    for entry in entries:
        for raw_d in entry.get("discrepancy_records", []):
            did = raw_d.get("discrepancy_id")
            if did and did not in seen_disc_ids:
                seen_disc_ids.add(did)
                if not (raw_d.get("resolved") is True and raw_d.get("status") == "resolved"):
                    unresolved_discrepancies += 1

    return {
        "total_entries": total,
        "pending_entries": pending,
        "in_review_entries": in_review,
        "approved_entries": approved,
        "rejected_entries": rejected,
        "discrepancy_entries": discrepancies,
        "unresolved_discrepancies": unresolved_discrepancies,
        "unresolved_source_currency_entries": currency_unconfirmed,
        "audit_trail_events": len(workspace.get("audit_trail", [])),
        "production_status": (
            "READY_FOR_MIGRATION_REVIEW"
            if total > 0 and approved == total and unresolved_discrepancies == 0 and currency_unconfirmed == 0
            else "NOT_PRODUCTION_READY"
        ),
    }


def get_entry_view(
    workspace: dict[str, Any],
    entry_id_or_section: str,
    *,
    chunks_index: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Return a single statutory entry view joined with its corpus chunks and source metadata."""
    idx = chunks_index if chunks_index is not None else load_chunks_index()
    target = entry_id_or_section.strip()
    matched = next(
        (
            e
            for e in workspace.get("entries", [])
            if e["entry_id"] == target or e["section_or_schedule"] == target
        ),
        None,
    )
    if matched is None:
        raise KeyError(f"Review entry not found: {entry_id_or_section!r}")

    chunks = [
        {
            "chunk_id": cid,
            "page_start": idx[cid]["page_start"] if cid in idx else None,
            "page_end": idx[cid]["page_end"] if cid in idx else None,
            "source_hash": idx[cid]["source_hash"] if cid in idx else None,
            "chunk_text": idx[cid]["chunk_text"] if cid in idx else None,
        }
        for cid in matched["chunk_ids"]
    ]
    return {
        "entry_id": matched["entry_id"],
        "section_or_schedule": matched["section_or_schedule"],
        "section_title": matched["section_title"],
        "source_page_references": matched["source_page_references"],
        "baseline_source_reference": matched["baseline_source_reference"],
        "automated_comparison_status": matched["automated_comparison_status"],
        "currency_status": matched["currency_status"],
        "discrepancy_references": matched["discrepancy_references"],
        "legal_questions": matched["legal_questions"],
        "reviewer_decision": matched["reviewer_decision"],
        "chunks": chunks,
    }


def get_section_143_screen(workspace: dict[str, Any]) -> dict[str, Any]:
    """Return the dedicated Section 143(2) / BSA-DISC-001 discrepancy review screen."""
    pkg = workspace.get("section_143_package")
    if not pkg:
        raise KeyError("section_143_package missing from workspace")
    entry_view = get_entry_view(workspace, "143")
    return {
        "screen": "SECTION_143_2_DISCREPANCY_REVIEW",
        "discrepancy_record": pkg["discrepancy_record"],
        "page_reference": pkg["page_reference"],
        "section_reference": pkg["section_reference"],
        "baseline_pdf_sha256": pkg["baseline_pdf_sha256"],
        "raw_pdf_wording": pkg["raw_pdf_wording"],
        "extracted_operative_text": pkg["extracted_operative_text"],
        "processed_corpus_wording": pkg["processed_corpus_wording"],
        "difference_classification": pkg["difference_classification"],
        "entry_status": entry_view["reviewer_decision"],
    }


def lookup_verified_bsa_section(
    entry_id_or_section: str,
    *,
    workspace: dict[str, Any] | None = None,
    chunks_index: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Fail-closed BSA lookup: never returns pending_review/unresolved records as authority."""
    ws = workspace if workspace is not None else load_workspace(DEFAULT_WORKSPACE_PATH)
    try:
        verify_audit_trail(ws)
    except ValueError as exc:
        return {
            "status": "blocked_invalid_metadata",
            "verified": False,
            "reason": str(exc),
            "chunks": [],
        }

    target = entry_id_or_section.strip()
    if not target:
        return {
            "status": "invalid_input",
            "verified": False,
            "reason": "empty_section_identifier",
            "chunks": [],
        }

    entry = next(
        (
            e
            for e in ws.get("entries", [])
            if e.get("entry_id") == target or e.get("section_or_schedule") == target
        ),
        None,
    )
    if entry is None:
        return {
            "status": "not_found",
            "verified": False,
            "reason": f"unknown_bsa_section:{target}",
            "chunks": [],
        }

    try:
        rec = _to_human_review_record(entry, ws)
    except Exception as exc:
        return {
            "status": "blocked_invalid_metadata",
            "verified": False,
            "entry_id": entry.get("entry_id"),
            "reason": f"invalid_governance_metadata:{type(exc).__name__}",
            "chunks": [],
        }

    if rec.review_status != "human_verified" or rec.reviewer_sign_off is not True:
        return {
            "status": "blocked_unverified",
            "verified": False,
            "entry_id": entry["entry_id"],
            "section_or_schedule": entry["section_or_schedule"],
            "review_status": rec.review_status,
            "reason": "entry_not_human_verified_or_unsigned",
            "chunks": [],
        }

    unresolved = [
        d.discrepancy_id
        for d in rec.discrepancy_records
        if not (d.resolved is True and d.status == "resolved")
    ]
    if unresolved:
        return {
            "status": "blocked_unresolved_discrepancy",
            "verified": False,
            "entry_id": entry["entry_id"],
            "section_or_schedule": entry["section_or_schedule"],
            "unresolved_discrepancies": unresolved,
            "reason": "unresolved_discrepancy_present",
            "chunks": [],
        }

    view = get_entry_view(ws, target, chunks_index=chunks_index)
    return {
        "status": "verified",
        "verified": True,
        "entry_id": view["entry_id"],
        "section_or_schedule": view["section_or_schedule"],
        "source_page_references": view["source_page_references"],
        "baseline_source_reference": view["baseline_source_reference"],
        "chunks": view["chunks"],
    }


def _to_human_review_record(
    entry: dict[str, Any],
    workspace: dict[str, Any],
) -> HumanReviewRecord:
    dec = entry["reviewer_decision"]
    discs: list[DiscrepancyRecord] = []
    sec143_disc = workspace.get("section_143_package", {}).get("discrepancy_record")
    for raw_d in entry.get("discrepancy_records", []):
        discs.append(DiscrepancyRecord.model_validate(raw_d))
    seen_ids = {d.discrepancy_id for d in discs}
    for d_ref in entry.get("discrepancy_references", []):
        if sec143_disc and sec143_disc.get("discrepancy_id") == d_ref and d_ref not in seen_ids:
            discs.append(DiscrepancyRecord.model_validate(sec143_disc))
            seen_ids.add(d_ref)

    return HumanReviewRecord.model_validate(
        {
            "section_identifier": entry["section_or_schedule"],
            "chunk_ids": entry["chunk_ids"],
            "source_page_references": entry["source_page_references"],
            "source_document_hash": entry["baseline_source_reference"]["source_hash"],
            "review_status": dec["persisted_enum_status"],
            "reviewer_identity_or_role": dec.get("reviewer_identity_or_role"),
            "review_date": dec.get("review_date"),
            "verification_notes": dec.get("verification_notes"),
            "verification_evidence": dec.get("evidence_reference"),
            "discrepancy_records": [d.model_dump(mode="python") for d in discs],
            "reopen_reason": dec.get("reopen_reason"),
            "reviewer_sign_off": dec.get("sign_off", False),
        }
    )


def adjudicate_section_143_discrepancy(
    workspace: dict[str, Any],
    *,
    resolution_notes: str,
    resolved_by_role: str,
    resolved_date: str,
) -> dict[str, Any]:
    """Resolve BSA-DISC-001 via bsa_review.resolve_discrepancy() and append to audit trail."""
    updated = json.loads(json.dumps(workspace))
    pkg = updated["section_143_package"]
    disc = DiscrepancyRecord.model_validate(pkg["discrepancy_record"])
    resolved_disc = resolve_discrepancy(
        disc,
        resolution_notes=resolution_notes,
        resolved_by_role=resolved_by_role,
        resolved_date=resolved_date,
    )
    pkg["discrepancy_record"] = resolved_disc.model_dump(mode="json")
    pkg["reviewer_decision_fields"] = {
        "resolution_notes": resolved_disc.resolution_notes,
        "resolved_by_role": resolved_disc.resolved_by_role,
        "resolved_date": resolved_disc.resolved_date,
        "resolved": resolved_disc.resolved,
    }
    _append_audit_event(
        updated,
        {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "action": "adjudicate_discrepancy",
            "discrepancy_id": resolved_disc.discrepancy_id,
            "previous_status": disc.status,
            "new_status": resolved_disc.status,
            "actor_role": resolved_disc.resolved_by_role,
            "action_date": resolved_disc.resolved_date,
            "evidence_reference": resolved_disc.resolution_notes,
        },
    )
    return updated


def record_entry_decision(
    workspace: dict[str, Any],
    entry_id_or_section: str,
    *,
    target_status: ReviewWorkflowStatus,
    reviewer_identity_or_role: str | None = None,
    review_date: str | None = None,
    verification_notes: str | None = None,
    verification_evidence: str | None = None,
    reopen_reason: str | None = None,
    reviewer_sign_off: bool = False,
    new_discrepancy: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate and record a reviewer decision via bsa_review.transition_review_status()."""
    updated = json.loads(json.dumps(workspace))
    enum_to_display = updated["workspace_metadata"]["display_label_to_enum_mapping"]
    rev_map = {v: k for k, v in enum_to_display.items()}

    target = entry_id_or_section.strip()
    idx = next(
        (
            i
            for i, e in enumerate(updated.get("entries", []))
            if e["entry_id"] == target or e["section_or_schedule"] == target
        ),
        None,
    )
    if idx is None:
        raise KeyError(f"Review entry not found: {entry_id_or_section!r}")

    entry = updated["entries"][idx]
    if new_discrepancy is not None:
        disc_obj = DiscrepancyRecord.model_validate(new_discrepancy)
        entry.setdefault("discrepancy_records", []).append(disc_obj.model_dump(mode="json"))
        if disc_obj.discrepancy_id not in entry.get("discrepancy_references", []):
            entry.setdefault("discrepancy_references", []).append(disc_obj.discrepancy_id)

    current_rec = _to_human_review_record(entry, updated)
    next_rec = transition_review_status(
        current_rec,
        target_status,
        reviewer_identity_or_role=reviewer_identity_or_role,
        review_date=review_date,
        verification_notes=verification_notes,
        verification_evidence=verification_evidence,
        reopen_reason=reopen_reason,
        reviewer_sign_off=reviewer_sign_off,
    )

    entry["reviewer_decision"] = {
        "display_label": rev_map.get(next_rec.review_status, next_rec.review_status),
        "persisted_enum_status": next_rec.review_status,
        "reviewer_identity_or_role": next_rec.reviewer_identity_or_role,
        "review_date": next_rec.review_date,
        "verification_notes": next_rec.verification_notes,
        "evidence_reference": next_rec.verification_evidence,
        "reopen_reason": next_rec.reopen_reason,
        "sign_off": next_rec.reviewer_sign_off,
    }

    _append_audit_event(
        updated,
        {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "action": "transition_review_status",
            "entry_id": entry["entry_id"],
            "section_or_schedule": entry["section_or_schedule"],
            "previous_status": current_rec.review_status,
            "new_status": next_rec.review_status,
            "reviewer_identity_or_role": next_rec.reviewer_identity_or_role,
            "review_date": next_rec.review_date,
            "evidence_reference": next_rec.verification_evidence,
            "sign_off": next_rec.reviewer_sign_off,
        },
    )
    return updated


def prioritize_entries_by_citation_frequency(
    workspace: dict[str, Any],
    bail_corpus_records: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Return a read-only, deterministic citation-frequency ranking of the 172 BSA entries.

    Does not mutate workspace, verification_status, reviewer_sign_off, or audit_trail.
    Citation frequency never indicates legal importance, validity, correctness, or approval.
    """
    import re as _re

    verify_audit_trail(workspace)
    records = bail_corpus_records if isinstance(bail_corpus_records, list) else []

    entries = workspace.get("entries", [])
    valid_sections: dict[str, str] = {}
    for entry in entries:
        sec = str(entry.get("section_or_schedule", "")).strip()
        if sec.isdigit():
            valid_sections[sec] = entry["entry_id"]

    # Track unique citing record keys per section so duplicate mentions in one record count once
    section_refs: dict[str, set[str]] = {entry["entry_id"]: set() for entry in entries}
    bsa_sec_pat = _re.compile(
        r"\b(?:section|sec\.?|s\.?)\s+(\d{1,3})\s+(?:of\s+(?:the\s+)?)?(?:bsa|bharatiya\s+sakshya\s+adhiniyam)\b"
        r"|\b(?:bsa|bharatiya\s+sakshya\s+adhiniyam)\s+(?:section|sec\.?|s\.?)?\s*(\d{1,3})\b",
        _re.IGNORECASE,
    )

    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            continue
        rec_key = str(rec.get("chunk_id") or rec.get("case_id") or f"row_{idx}").strip()
        if not rec_key:
            continue
        blob_parts = [
            str(rec.get("bsa_sections") or ""),
            str(rec.get("special_laws") or ""),
            str(rec.get("chunk_text") or ""),
        ]
        blob = " ".join(blob_parts)
        if not blob.strip():
            continue
        for match in bsa_sec_pat.finditer(blob):
            sec_num = (match.group(1) or match.group(2) or "").strip().lstrip("0") or "0"
            entry_id = valid_sections.get(sec_num)
            if entry_id:
                section_refs[entry_id].add(rec_key)

    ranked: list[dict[str, Any]] = []
    for entry in entries:
        eid = entry["entry_id"]
        decision = entry.get("reviewer_decision") or {}
        base_src = entry.get("baseline_source_reference") or {}
        ranked.append(
            {
                "entry_id": eid,
                "section_or_schedule": entry.get("section_or_schedule"),
                "section_title": entry.get("section_title"),
                "citation_count": len(section_refs.get(eid, set())),
                "source_page_references": entry.get("source_page_references"),
                "source_doc_hash": base_src.get("source_hash"),
                "verification_status": decision.get("persisted_enum_status", "pending_review"),
                "reviewer_sign_off": bool(decision.get("sign_off", False)),
                "prioritization_disclaimer": (
                    "Citation frequency reflects corpus reference count only and does NOT indicate "
                    "legal importance, validity, correctness, or approval."
                ),
            }
        )

    ranked.sort(key=lambda item: (-item["citation_count"], str(item["entry_id"])))
    for rank_idx, item in enumerate(ranked, start=1):
        item["priority_rank"] = rank_idx
    return ranked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline BSA Human Legal Review Workspace CLI")
    parser.add_argument("--workspace", type=Path, default=DEFAULT_WORKSPACE_PATH)
    parser.add_argument("--dashboard", action="store_true", help="Print review progress dashboard")
    parser.add_argument("--view", type=str, help="Inspect one statutory entry by entry_id or section")
    parser.add_argument("--sec143", action="store_true", help="Inspect Section 143(2) discrepancy screen")
    args = parser.parse_args(argv)

    ws = load_workspace(args.workspace)
    if args.dashboard:
        print(json.dumps(get_progress_dashboard(ws), indent=2))
        return 0
    if args.view:
        print(json.dumps(get_entry_view(ws, args.view), indent=2, ensure_ascii=False))
        return 0
    if args.sec143:
        print(json.dumps(get_section_143_screen(ws), indent=2, ensure_ascii=False))
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
