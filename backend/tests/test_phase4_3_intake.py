"""Tests for Phase 4.3 external BSA evidence intake validation."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pypdf import PdfWriter

from scripts.validate_bsa_intake import DEFAULT_INTAKE_DIR, validate_intake_directory


def _write_dummy_pdf(path: Path, pages: int = 1) -> str:
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=200, height=200)
    with path.open("wb") as fh:
        writer.write(fh)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_default_phase4_3_intake_dir_validates_supplied_pdf(tmp_path: Path) -> None:
    # Empty directory -> EMPTY_AWAITING_SOURCES
    empty_report = validate_intake_directory(tmp_path)
    assert empty_report["status"] == "EMPTY_AWAITING_SOURCES"
    assert empty_report["pdf_count"] == 0

    # Default intake directory now contains the supplied 2025-10-06 BSA PDF + manifest
    report = validate_intake_directory(DEFAULT_INTAKE_DIR)
    assert report["status"] == "PASS"
    assert report["pdf_count"] == 1
    assert report["documents"][0]["stored_filename"] == "a2023-47.pdf"
    assert report["documents"][0]["missing_fields"] == []
    assert report["documents"][0]["mismatches"] == []
    assert report["documents"][0]["intake_status"] == "READY_FOR_PROVENANCE_REVIEW"


def test_intake_validator_detects_missing_manifest_duplicates_and_conflicts(tmp_path: Path) -> None:
    pdf1 = tmp_path / "bsa_new.pdf"
    sha1 = _write_dummy_pdf(pdf1, pages=2)

    # Missing manifest -> FAIL
    rep1 = validate_intake_directory(tmp_path)
    assert rep1["status"] == "FAIL"
    assert rep1["documents"][0]["actual_sha256"] == sha1
    assert rep1["documents"][0]["actual_page_count"] == 2
    assert rep1["documents"][0]["intake_status"] == "SOURCE_PROVENANCE_INCOMPLETE"

    # Valid complete manifest -> PASS
    manifest = {
        "document_id": "BSA-SRC-007",
        "exact_official_url": "https://www.indiacode.nic.in/handle/123456789/21494",
        "issuing_authority": "Ministry of Law and Justice",
        "document_title": "The Bharatiya Sakshya Adhiniyam, 2023",
        "publication_date": "2023-12-25",
        "retrieval_timestamp": "2026-12-20T16:00:00Z",
        "original_filename": "a2023-47.pdf",
        "stored_filename": "bsa_new.pdf",
        "sha256": sha1,
        "pdf_page_count": 2,
        "source_classification": "consolidated_text",
        "authentication_status": "SOURCE_PROVENANCE_UNVERIFIED",
        "reviewer_verification_status": "PENDING_HUMAN_REVIEW",
        "notes_and_limitations": "Downloaded via browser",
    }
    (tmp_path / "bsa_new.pdf.manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    rep2 = validate_intake_directory(tmp_path)
    assert rep2["status"] == "PASS"
    assert rep2["documents"][0]["intake_status"] == "READY_FOR_PROVENANCE_REVIEW"

    # Duplicate PDF + conflicting document_id -> FAIL
    pdf2 = tmp_path / "bsa_copy.pdf"
    _write_dummy_pdf(pdf2, pages=2)
    manifest2 = {**manifest, "stored_filename": "bsa_copy.pdf"}
    (tmp_path / "bsa_copy.pdf.manifest.json").write_text(json.dumps(manifest2), encoding="utf-8")
    rep3 = validate_intake_directory(tmp_path)
    assert rep3["status"] == "FAIL"
    assert len(rep3["duplicate_sha256"]) == 1
    assert len(rep3["conflicting_document_ids"]) == 1


def test_intake_validator_rejects_invalid_hash_page_mismatch_and_malformed_json(tmp_path: Path) -> None:
    pdf = tmp_path / "bsa_bad.pdf"
    sha = _write_dummy_pdf(pdf, pages=3)

    base_manifest = {
        "document_id": "BSA-SRC-BAD",
        "exact_official_url": "https://www.indiacode.nic.in/handle/123456789/21494",
        "issuing_authority": "Ministry of Law and Justice",
        "document_title": "The Bharatiya Sakshya Adhiniyam, 2023",
        "publication_date": "2023-12-25",
        "retrieval_timestamp": "2026-12-20T16:00:00Z",
        "original_filename": "a2023-47.pdf",
        "stored_filename": "bsa_bad.pdf",
        "sha256": sha,
        "pdf_page_count": 3,
        "source_classification": "consolidated_text",
        "authentication_status": "SOURCE_PROVENANCE_UNVERIFIED",
        "reviewer_verification_status": "PENDING_HUMAN_REVIEW",
        "notes_and_limitations": "Test case",
    }

    # Invalid hash -> FAIL
    bad_hash_manifest = {**base_manifest, "sha256": "0" * 64}
    (tmp_path / "bsa_bad.pdf.manifest.json").write_text(json.dumps(bad_hash_manifest), encoding="utf-8")
    rep_hash = validate_intake_directory(tmp_path)
    assert rep_hash["status"] == "FAIL"
    assert any("sha256_mismatch" in m for m in rep_hash["documents"][0]["mismatches"])

    # Page-count mismatch -> FAIL
    bad_page_manifest = {**base_manifest, "pdf_page_count": 99}
    (tmp_path / "bsa_bad.pdf.manifest.json").write_text(json.dumps(bad_page_manifest), encoding="utf-8")
    rep_page = validate_intake_directory(tmp_path)
    assert rep_page["status"] == "FAIL"
    assert any("page_count_mismatch" in m for m in rep_page["documents"][0]["mismatches"])

    # Malformed JSON manifest -> FAIL
    (tmp_path / "bsa_bad.pdf.manifest.json").write_text("{not valid json", encoding="utf-8")
    rep_json = validate_intake_directory(tmp_path)
    assert rep_json["status"] == "FAIL"
    assert "malformed_manifest_json" in rep_json["documents"][0]["mismatches"]
