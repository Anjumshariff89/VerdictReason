"""Isolated offline tests for Phase 3C.3 BSA corpus inventory, comparison, and governance."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.bsa_audit import (
    EXPECTED_BSA_PDF_SHA256,
    build_inventory,
    run_offline_audit,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_RAW_DIR = _REPO_ROOT / "backend" / "data" / "raw" / "bsa"
_PROC_DIR = _REPO_ROOT / "backend" / "data" / "processed" / "bsa_offline"


def test_real_offline_corpus_inventory_and_audit_preserve_pending_review() -> None:
    pdf_path = _RAW_DIR / "a2023-47.pdf"
    meta_path = _RAW_DIR / "a2023-47.meta.json"
    chunks_path = _PROC_DIR / "bsa_2023_act47__as_on_2025-10-06.chunks.jsonl"
    checklist_path = _PROC_DIR / "a2023-47.human_review_checklist.md"
    operative_path = _PROC_DIR / "a2023-47.operative.txt"

    result = run_offline_audit(
        pdf_path=pdf_path,
        meta_path=meta_path,
        chunks_path=chunks_path,
        checklist_path=checklist_path,
        operative_text_path=operative_path,
        audit_timestamp="2026-12-20T12:00:00Z",
    )

    inv = result["inventory"]
    assert inv["total_checklist_entries"] == 172
    assert inv["total_chunks"] == 184
    assert inv["unique_chunk_ids"] == 184
    assert inv["duplicate_chunk_ids"] == []
    assert inv["missing_section_identifiers"] == []
    assert inv["missing_source_references"] == []
    assert inv["missing_or_invalid_source_hashes"] == []
    assert inv["unmapped_chunks"] == []
    assert inv["phantom_checklist_chunks"] == []
    assert inv["pdf_sha256"] == EXPECTED_BSA_PDF_SHA256
    assert inv["pdf_sha256_matches_expected"] is True

    # Automated comparison never sets human_verified or reviewer_sign_off=True
    assert len(result["entries"]) == 172
    assert all(e["currency_status"] == "currency_unconfirmed" for e in result["entries"])
    assert all(e["review_record"]["review_status"] == "pending_review" for e in result["entries"])
    assert all(e["review_record"]["reviewer_sign_off"] is False for e in result["entries"])

    # Section 143 discrepancy is tracked under existing governance constraints
    assert result["discrepancy_count"] == 1
    assert result["discrepancies"][0]["discrepancy_id"] == "BSA-DISC-001"
    assert result["discrepancies"][0]["status"] == "awaiting_legal_confirmation"

    # Original corpus files remain unmodified and pending_review
    raw_chunks = [
        json.loads(line)
        for line in chunks_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(raw_chunks) == 184
    assert all(ch["verification_status"] == "pending_review" for ch in raw_chunks)


def test_inventory_detects_duplicates_missing_refs_and_invalid_hashes(tmp_path: Path) -> None:
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n")
    pdf_hash = hashlib.sha256(pdf_file.read_bytes()).hexdigest()

    chunks_file = tmp_path / "chunks.jsonl"
    chunks_file.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "chunk_id": "dup_id",
                        "section_number": "1",
                        "source_url": "https://www.indiacode.nic.in/x",
                        "source_hash": pdf_hash,
                        "chunk_text": "1. Title.",
                    }
                ),
                json.dumps(
                    {
                        "chunk_id": "dup_id",
                        "section_number": "",
                        "source_url": "",
                        "source_hash": "bad-hash",
                        "chunk_text": "2. Body.",
                    }
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    checklist_file = tmp_path / "checklist.md"
    checklist_file.write_text(
        "| Section | Heading | PDF Page Range | Chunk IDs | Review Status |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        "| `1` | Short title | 1 | `dup_id` | `pending_review` |\n",
        encoding="utf-8",
    )

    inv, _, _ = build_inventory(
        pdf_path=pdf_file,
        chunks_path=chunks_file,
        checklist_path=checklist_file,
        expected_sha256=pdf_hash,
    )
    assert inv.duplicate_chunk_ids == ["dup_id"]
    assert inv.missing_section_identifiers == ["dup_id"]
    assert inv.missing_source_references == ["dup_id"]
    assert inv.missing_or_invalid_source_hashes == ["dup_id"]


def test_source_unavailable_and_currency_unconfirmed_remain_pending_review(tmp_path: Path) -> None:
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\nsample\n")
    pdf_hash = hashlib.sha256(pdf_file.read_bytes()).hexdigest()

    meta_file = tmp_path / "meta.json"
    meta_file.write_text(
        json.dumps(
            {
                "document_id": "bsa_test",
                "source_url": "https://www.indiacode.nic.in/handle/123456789/21494",
                "source_version": "as_on_2025-10-06",
            }
        ),
        encoding="utf-8",
    )

    chunks_file = tmp_path / "chunks.jsonl"
    chunks_file.write_text(
        json.dumps(
            {
                "chunk_id": "c1",
                "section_number": "1",
                "source_url": "https://www.indiacode.nic.in/handle/123456789/21494",
                "source_hash": pdf_hash,
                "chunk_text": "1. Short title.",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    checklist_file = tmp_path / "checklist.md"
    checklist_file.write_text(
        "| Section | Heading | PDF Page Range | Chunk IDs | Review Status |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n"
        "| `1` | Short title | 1 | `c1` | `pending_review` |\n",
        encoding="utf-8",
    )

    # Missing operative text -> source_unavailable and remains pending_review
    res = run_offline_audit(
        pdf_path=pdf_file,
        meta_path=meta_file,
        chunks_path=chunks_file,
        checklist_path=checklist_file,
        operative_text_path=tmp_path / "nonexistent.txt",
        audit_timestamp="2026-12-20T12:00:00Z",
    )
    assert res["entries"][0]["automated_comparison_outcome"] == "source_unavailable"
    assert res["entries"][0]["currency_status"] == "currency_unconfirmed"
    assert res["entries"][0]["review_record"]["review_status"] == "pending_review"
    assert res["entries"][0]["review_record"]["reviewer_sign_off"] is False

    # Missing evidence / bad hash cannot bypass HumanReviewRecord validation
    from src.bsa_review import HumanReviewRecord

    with pytest.raises(ValidationError):
        HumanReviewRecord(
            section_identifier="1",
            chunk_ids=("c1",),
            source_page_references="1",
            source_document_hash="invalid",
            review_status="human_verified",
        )
