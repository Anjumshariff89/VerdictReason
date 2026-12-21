"""Offline read-only validator for Phase 4.3 external BSA source intake."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

from pypdf import PdfReader

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INTAKE_DIR = REPO_ROOT / "backend" / "data" / "raw" / "bsa" / "intake_phase_4_3"

REQUIRED_MANIFEST_FIELDS = (
    "document_id",
    "exact_official_url",
    "issuing_authority",
    "document_title",
    "publication_date",
    "retrieval_timestamp",
    "original_filename",
    "stored_filename",
    "sha256",
    "pdf_page_count",
    "source_classification",
    "authentication_status",
    "reviewer_verification_status",
    "notes_and_limitations",
)

_PLACEHOLDERS = frozenset({"", "n/a", "na", "none", "null", "placeholder", "tbd", "todo", "unknown"})


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def validate_intake_directory(intake_dir: Path = DEFAULT_INTAKE_DIR) -> dict[str, Any]:
    """Inspect incoming PDFs and sidecar manifests without modifying original bytes."""
    if not intake_dir.is_dir():
        return {
            "intake_dir": str(intake_dir),
            "status": "FAIL",
            "detail": "Intake directory does not exist.",
            "pdf_count": 0,
            "documents": [],
            "duplicate_sha256": [],
            "conflicting_document_ids": [],
        }

    pdfs = sorted(intake_dir.glob("*.pdf"))
    seen_hashes: dict[str, list[str]] = {}
    seen_doc_ids: dict[str, list[str]] = {}
    documents: list[dict[str, Any]] = []
    has_failures = False

    for pdf_path in pdfs:
        actual_sha = _sha256_file(pdf_path)
        seen_hashes.setdefault(actual_sha, []).append(pdf_path.name)
        try:
            page_count: int | None = len(PdfReader(str(pdf_path)).pages)
            pdf_readable = True
        except Exception:
            page_count = None
            pdf_readable = False
            has_failures = True

        manifest_path = pdf_path.with_suffix(pdf_path.suffix + ".manifest.json")
        missing_fields: list[str] = []
        mismatches: list[str] = []
        doc_id: str | None = None

        if not manifest_path.is_file():
            missing_fields = list(REQUIRED_MANIFEST_FIELDS)
            has_failures = True
        else:
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, ValueError):
                manifest = None
            if not isinstance(manifest, dict):
                mismatches.append("malformed_manifest_json")
                has_failures = True
            else:
                for field in REQUIRED_MANIFEST_FIELDS:
                    val = manifest.get(field)
                    if val is None or (isinstance(val, str) and val.strip().lower() in _PLACEHOLDERS):
                        missing_fields.append(field)
                if missing_fields:
                    has_failures = True

                doc_id_raw = str(manifest.get("document_id") or "").strip()
                if doc_id_raw:
                    doc_id = doc_id_raw
                    seen_doc_ids.setdefault(doc_id, []).append(pdf_path.name)

                declared_sha = str(manifest.get("sha256") or "").strip().lower()
                if declared_sha and declared_sha != actual_sha:
                    mismatches.append(f"sha256_mismatch(declared={declared_sha}, actual={actual_sha})")
                    has_failures = True

                declared_pages = manifest.get("pdf_page_count")
                if declared_pages is not None and page_count is not None and declared_pages != page_count:
                    mismatches.append(f"page_count_mismatch(declared={declared_pages}, actual={page_count})")
                    has_failures = True

        doc_status = (
            "READY_FOR_PROVENANCE_REVIEW"
            if (pdf_readable and not missing_fields and not mismatches)
            else "SOURCE_PROVENANCE_INCOMPLETE"
        )
        documents.append(
            {
                "stored_filename": pdf_path.name,
                "document_id": doc_id,
                "actual_sha256": actual_sha,
                "actual_page_count": page_count,
                "pdf_readable": pdf_readable,
                "manifest_present": manifest_path.is_file(),
                "missing_fields": missing_fields,
                "mismatches": mismatches,
                "intake_status": doc_status,
            }
        )

    dup_hashes = [
        {"sha256": sha, "files": files}
        for sha, files in seen_hashes.items()
        if len(files) > 1
    ]
    conflict_ids = [
        {"document_id": did, "files": files}
        for did, files in seen_doc_ids.items()
        if len(files) > 1
    ]
    if dup_hashes or conflict_ids:
        has_failures = True

    overall = (
        "EMPTY_AWAITING_SOURCES"
        if not pdfs
        else ("FAIL" if has_failures else "PASS")
    )
    return {
        "intake_dir": str(intake_dir),
        "status": overall,
        "pdf_count": len(pdfs),
        "documents": documents,
        "duplicate_sha256": dup_hashes,
        "conflicting_document_ids": conflict_ids,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate Phase 4.3 external BSA source intake")
    parser.add_argument("--intake-dir", type=Path, default=DEFAULT_INTAKE_DIR)
    args = parser.parse_args(argv)
    report = validate_intake_directory(args.intake_dir)
    print(json.dumps(report, indent=2))
    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
