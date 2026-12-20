"""Phase 3C: Provenance-first offline ingestion CLI for BSA/IEA statutory text.

Produces offline JSONL chunks and manifest artifacts only; never writes to
production Supabase or modifies live database tables.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys
from typing import Any

from src.bsa_corpus import (
    StatutoryChunk,
    StatutorySourceMetadata,
    chunk_statutory_text,
    compute_sha256,
    detect_extraction_warnings,
    validate_statutory_extraction,
)

DEFAULT_OFFLINE_OUT = Path("data") / "processed" / "bsa_offline"


@dataclass
class OfflineIngestionReport:
    status: str
    document_id: str
    source_hash: str
    duplicate_detected: bool
    chunk_count: int
    pending_review_count: int
    human_verified_count: int
    rejected_count: int
    extraction_warnings: list[str]
    wrote_artifacts: bool
    output_dir: str | None = None
    chunks: list[StatutoryChunk] | None = None
    pages_extracted: int = 0
    validation_summary: dict[str, Any] | None = None


def _extract_pdf_pages(input_path: Path) -> list[dict[str, Any]]:
    """Extract native text page-by-page using pypdf without altering legal wording."""
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError(
            "pypdf is required for PDF extraction; install backend/requirements-ingestion.txt"
        ) from exc

    reader = PdfReader(str(input_path))
    pages: list[dict[str, Any]] = []
    for idx, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        pages.append({"page": idx, "text": text})
    return pages


def _split_pdf_sections(pages: list[dict[str, Any]]) -> tuple[str, str, str]:
    """Separate front-matter, operative statutory text (incl. Schedule), and Statement of Objects."""
    front_parts: list[str] = []
    operative_parts: list[str] = []
    sor_parts: list[str] = []

    in_operative = False
    in_sor = False
    for p in pages:
        pno = p["page"]
        txt = p["text"]
        if not in_operative and "BE it enacted by Parliament" in txt:
            in_operative = True
        if in_operative and not in_sor and "STATEMENT OF OBJECTS AND REASONS" in txt:
            in_sor = True

        tagged = f"[PAGE {pno}]\n{txt}"
        if in_sor:
            sor_parts.append(tagged)
        elif in_operative:
            operative_parts.append(tagged)
        else:
            front_parts.append(tagged)

    if not operative_parts:
        operative_parts = [f"[PAGE {p['page']}]\n{p['text']}" for p in pages]
    return "\n\n".join(front_parts), "\n\n".join(operative_parts), "\n\n".join(sor_parts)


def _extract_text_from_file(input_path: Path) -> str:
    if not input_path.is_file():
        raise FileNotFoundError(f"Source file not found: {input_path}")
    suffix = input_path.suffix.lower()
    if suffix == ".pdf":
        pages = _extract_pdf_pages(input_path)
        _, operative, _ = _split_pdf_sections(pages)
        return operative
    if suffix in {".txt", ".md", ".html", ".htm", ".json"}:
        raw = input_path.read_text(encoding="utf-8")
        if suffix == ".json":
            obj = json.loads(raw)
            if isinstance(obj, dict) and "text" in obj:
                return str(obj["text"])
        return raw
    raise ValueError(
        f"Unsupported binary/unparsed format {suffix!r}; supply extracted text (.txt/.html/.json) "
        "or .pdf with pypdf installed."
    )


def run_offline_ingestion(
    input_path: Path,
    metadata_path: Path,
    *,
    output_dir: Path = DEFAULT_OFFLINE_OUT,
    dry_run: bool = True,
    validate_source_only: bool = False,
    confirm_ingestion: bool = False,
) -> OfflineIngestionReport:
    """Validate source, detect duplicates, chunk statutory text, and optionally persist offline."""
    if not input_path.is_file():
        raise FileNotFoundError(f"Source file not found: {input_path}")
    if not metadata_path.is_file():
        raise FileNotFoundError(f"Metadata file not found: {metadata_path}")

    raw_meta = json.loads(metadata_path.read_text(encoding="utf-8"))
    computed_hash = compute_sha256(input_path)
    if raw_meta.get("source_hash") and raw_meta["source_hash"].lower() != computed_hash:
        raise ValueError(
            "source_hash in metadata does not match SHA-256 of the input source file"
        )
    raw_meta.setdefault("source_hash", computed_hash)
    meta = StatutorySourceMetadata.model_validate(raw_meta)

    manifest_path = output_dir / "manifest.json"
    existing_manifest: dict[str, Any] = {"documents": {}}
    if manifest_path.is_file():
        existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    doc_key = f"{meta.document_id}::{meta.source_version}"
    existing_hashes = {
        v.get("source_hash") for v in existing_manifest.get("documents", {}).values()
    }
    duplicate_detected = doc_key in existing_manifest.get("documents", {}) or (
        meta.source_hash in existing_hashes
    )

    if validate_source_only:
        return OfflineIngestionReport(
            status="validated",
            document_id=meta.document_id,
            source_hash=meta.source_hash,
            duplicate_detected=duplicate_detected,
            chunk_count=0,
            pending_review_count=0,
            human_verified_count=0,
            rejected_count=0,
            extraction_warnings=[],
            wrote_artifacts=False,
            output_dir=str(output_dir),
            chunks=[],
        )

    pdf_pages: list[dict[str, Any]] = []
    front_text = ""
    sor_text = ""
    if input_path.suffix.lower() == ".pdf":
        pdf_pages = _extract_pdf_pages(input_path)
        front_text, text, sor_text = _split_pdf_sections(pdf_pages)
    else:
        text = _extract_text_from_file(input_path)

    warnings = detect_extraction_warnings(text)
    validation = validate_statutory_extraction(text) if input_path.suffix.lower() == ".pdf" else None
    chunks = chunk_statutory_text(
        text,
        meta,
        require_page_provenance=bool(pdf_pages),
    )

    pending_cnt = sum(1 for c in chunks if c.verification_status == "pending_review")
    verified_cnt = sum(1 for c in chunks if c.verification_status == "human_verified")
    rejected_cnt = sum(1 for c in chunks if c.verification_status == "rejected")

    wrote = False
    if confirm_ingestion and not dry_run and not duplicate_detected:
        output_dir.mkdir(parents=True, exist_ok=True)
        chunks_path = output_dir / f"{meta.document_id}__{meta.source_version}.chunks.jsonl"
        with chunks_path.open("w", encoding="utf-8") as f:
            for ch in chunks:
                f.write(ch.model_dump_json() + "\n")

        if pdf_pages:
            stem = input_path.stem
            (output_dir / f"{stem}.extracted_pages.jsonl").write_text(
                "\n".join(json.dumps(p, ensure_ascii=False) for p in pdf_pages) + "\n",
                encoding="utf-8",
            )
            (output_dir / f"{stem}.operative.txt").write_text(text, encoding="utf-8")
            if front_text:
                (output_dir / f"{stem}.front_matter.txt").write_text(front_text, encoding="utf-8")
            if sor_text:
                (output_dir / f"{stem}.statement_of_objects_and_reasons.txt").write_text(
                    sor_text, encoding="utf-8"
                )
            checklist_lines = [
                f"# Human Review Checklist — {meta.document_title}",
                "",
                f"- **Document ID:** `{meta.document_id}`",
                f"- **Source SHA-256:** `{meta.source_hash}`",
                f"- **Source Verification Status:** `{meta.source_verification_status or 'unrecorded'}`",
                f"- **Extraction Verification Status:** `{meta.verification_status}` (must remain `pending_review` until human comparison)",
                f"- **Pages Extracted:** `{len(pdf_pages)}`",
                f"- **Chunks Generated:** `{len(chunks)}`",
                "- **Hyphenation Rule Applied:** Targeted PDF line-wrap fix `examination -in-\\nchief` -> `examination-in-chief` (Section 143 only).",
                "",
                "## Structural Validation Summary",
                f"- Sections detected: `{validation['sections_detected_count']}` (unique `{validation['unique_sections_count']}`)",
                f"- Missing sections: `{validation['missing_sections']}`",
                f"- Duplicate sections: `{validation['duplicate_sections']}`",
                f"- Sections in order: `{validation['sections_in_order']}`",
                f"- Chapters detected: `{validation['chapters_detected']}`",
                f"- Schedule present: `{validation['has_schedule']}` (Part A: `{validation['has_schedule_part_a']}`, Part B: `{validation['has_schedule_part_b']}`)",
                f"- Source extraction anomalies (raw PDF): `{validation['anomalies']}`",
                "",
                "## Provision-by-Provision Review Table",
                "",
                "| Section | Heading | PDF Page Range | Chunk IDs | Review Status | Reviewer Sign-Off | Notes / Discrepancies |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ]

            grouped_rows: dict[str, dict[str, Any]] = {}
            for ch in chunks:
                entry = grouped_rows.setdefault(
                    ch.section_number,
                    {
                        "heading": ch.section_title.replace("|", "\\|"),
                        "pages": [],
                        "chunk_ids": [],
                        "status": ch.verification_status,
                    },
                )
                if ch.page_start is not None:
                    entry["pages"].append(ch.page_start)
                if ch.page_end is not None:
                    entry["pages"].append(ch.page_end)
                entry["chunk_ids"].append(ch.chunk_id)

            for sec_num, info in grouped_rows.items():
                p_min = min(info["pages"])
                p_max = max(info["pages"])
                p_str = str(p_min) if p_min == p_max else f"{p_min}-{p_max}"
                c_str = ", ".join(f"`{cid}`" for cid in info["chunk_ids"])
                checklist_lines.append(
                    f"| `{sec_num}` | {info['heading']} | {p_str} | {c_str} | `{info['status']}` | [ ] | |"
                )

            (output_dir / f"{stem}.human_review_checklist.md").write_text(
                "\n".join(checklist_lines) + "\n", encoding="utf-8"
            )

        oversized_exceptions = [
            c.soft_limit_exception for c in chunks if c.soft_limit_exception is not None
        ]
        docs = existing_manifest.setdefault("documents", {})
        docs[doc_key] = {
            "document_id": meta.document_id,
            "source_version": meta.source_version,
            "source_hash": meta.source_hash,
            "document_type": meta.document_type,
            "source_verification_status": meta.source_verification_status,
            "extraction_verification_status": meta.verification_status,
            "verification_status": meta.verification_status,
            "pages_extracted": len(pdf_pages) if pdf_pages else None,
            "chunk_count": len(chunks),
            "chunks_file": chunks_path.name,
            "oversized_exceptions_count": len(oversized_exceptions),
            "oversized_exceptions": oversized_exceptions,
            "validation_summary": validation,
        }
        manifest_path.write_text(json.dumps(existing_manifest, indent=2), encoding="utf-8")
        wrote = True

    status = "duplicate_skipped" if duplicate_detected else ("ingested_offline" if wrote else "dry_run")
    return OfflineIngestionReport(
        status=status,
        document_id=meta.document_id,
        source_hash=meta.source_hash,
        duplicate_detected=duplicate_detected,
        chunk_count=len(chunks),
        pending_review_count=pending_cnt,
        human_verified_count=verified_cnt,
        rejected_count=rejected_cnt,
        extraction_warnings=warnings,
        wrote_artifacts=wrote,
        output_dir=str(output_dir),
        chunks=chunks,
        pages_extracted=len(pdf_pages),
        validation_summary=validation,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Offline BSA/IEA statutory ingestion pipeline (writes offline artifacts only)."
    )
    parser.add_argument("--input", required=True, type=Path, help="Path to statutory source file")
    parser.add_argument("--metadata", required=True, type=Path, help="Path to source metadata JSON")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OFFLINE_OUT)
    parser.add_argument("--dry-run", action="store_true", help="Run without writing offline artifacts")
    parser.add_argument("--validate-source", action="store_true", help="Validate source metadata only")
    parser.add_argument("--preview-chunks", type=int, default=0, help="Print first N generated chunks")
    parser.add_argument("--summary", action="store_true", help="Print summary counts")
    parser.add_argument(
        "--confirm-ingestion",
        action="store_true",
        help="Explicitly authorize writing offline JSONL/manifest artifacts",
    )
    args = parser.parse_args(argv)

    if not args.dry_run and not args.validate_source and not args.confirm_ingestion:
        print(
            "Refusing to write offline artifacts without --confirm-ingestion (or pass --dry-run).",
            file=sys.stderr,
        )
        return 2

    report = run_offline_ingestion(
        args.input,
        args.metadata,
        output_dir=args.output_dir,
        dry_run=args.dry_run,
        validate_source_only=args.validate_source,
        confirm_ingestion=args.confirm_ingestion,
    )

    if args.preview_chunks and report.chunks:
        for ch in report.chunks[: args.preview_chunks]:
            print(f"[{ch.chunk_id}] {ch.section_number} - {ch.section_title}")
            print(ch.chunk_text[:200])
            print("---")

    if args.summary or True:
        print(
            json.dumps(
                {
                    "status": report.status,
                    "document_id": report.document_id,
                    "source_hash": report.source_hash,
                    "duplicate_detected": report.duplicate_detected,
                    "chunk_count": report.chunk_count,
                    "pending_review_count": report.pending_review_count,
                    "human_verified_count": report.human_verified_count,
                    "rejected_count": report.rejected_count,
                    "extraction_warnings": report.extraction_warnings,
                    "wrote_artifacts": report.wrote_artifacts,
                },
                indent=2,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
