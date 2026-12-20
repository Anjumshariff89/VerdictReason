"""Phase 3C.3: Read-only BSA Corpus Inventory, Source Comparison & Governance Register Builder.

This module is strictly offline audit tooling. It NEVER modifies original PDF, chunk, or
checklist files, NEVER integrates with Supabase or production routes, and NEVER promotes any
corpus entry to `human_verified`.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from src.bsa_review import (
    DiscrepancyRecord,
    HumanReviewRecord,
    validate_review_record,
)

ComparisonOutcome = Literal[
    "verified_match",
    "text_mismatch",
    "missing_text",
    "extra_text",
    "numbering_mismatch",
    "heading_mismatch",
    "cross_reference_mismatch",
    "source_unavailable",
    "currency_unconfirmed",
    "requires_legal_interpretation",
]

CurrencyStatus = Literal["currency_confirmed", "currency_unconfirmed", "source_unavailable"]

EXPECTED_BSA_PDF_SHA256 = "554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5"
OFFICIAL_INDIACODE_PORTAL_URL = "https://www.indiacode.nic.in/handle/123456789/21494"
OFFICIAL_COMMENCEMENT_REF = "MHA Notification S.O. 849(E) dated 2024-02-23 (effective 2024-07-01)"


class CorpusInventoryReport(BaseModel):
    """Inventory metrics for the offline BSA corpus and human-review checklist."""

    model_config = ConfigDict(frozen=True)

    total_chunks: int
    unique_chunk_ids: int
    duplicate_chunk_ids: list[str]
    total_checklist_entries: int
    unique_statutory_sections: int
    missing_section_identifiers: list[str]
    missing_source_references: list[str]
    missing_or_invalid_source_hashes: list[str]
    unmapped_chunks: list[str]
    phantom_checklist_chunks: list[str]
    one_to_many_sections: dict[str, list[str]]
    pdf_sha256: str
    pdf_sha256_matches_expected: bool


class ChecklistEvidenceEntry(BaseModel):
    """Per-entry Phase 3C.3 governance & comparison record (never auto-promotes)."""

    model_config = ConfigDict(frozen=True)

    checklist_entry_id: str
    statutory_section: str
    section_heading: str
    source_page_references: str
    related_chunk_ids: tuple[str, ...]
    official_source_url: str
    source_document_id: str
    source_date: str
    source_hash: str
    automated_comparison_outcome: ComparisonOutcome
    currency_status: CurrencyStatus
    discrepancy_references: tuple[str, ...]
    human_reviewer_requirement: str
    verification_timestamp: str
    outstanding_questions: tuple[str, ...]
    review_record: HumanReviewRecord


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def _normalize_for_comparison(text: str) -> str:
    cleaned = re.sub(r"(?m)^\[PAGE\s+\d+\]\s*\n(?:\d{1,3}[ \t]*(?:\n|$))?", "", text)
    cleaned = re.sub(r"\[PAGE\s+\d+\]", "", cleaned)
    cleaned = re.sub(r"(?m)[ \t]*\bIndiaCode\b[ \t]*(?:\n|$)", "\n", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _strip_synthetic_chunk_prefix(chunk_text: str) -> str:
    lines = chunk_text.splitlines()
    if lines and (
        (lines[0].startswith("[Section ") and lines[0].endswith("(continued)]"))
        or lines[0] == "[THE SCHEDULE — See section 63(4)(c)]"
    ):
        return "\n".join(lines[1:])
    return chunk_text


def parse_checklist_rows(checklist_path: Path) -> list[dict[str, str]]:
    """Parse Markdown data rows from the offline human-review checklist."""
    rows: list[dict[str, str]] = []
    for line in checklist_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not line.startswith("| Section") and not line.startswith("| :---"):
            cols = [c.strip() for c in line.strip("|").split("|")]
            if len(cols) >= 5:
                rows.append(
                    {
                        "section_identifier": cols[0].strip("`"),
                        "heading": cols[1],
                        "page_range": cols[2],
                        "chunk_ids_raw": cols[3],
                        "review_status": cols[4].strip("`"),
                    }
                )
    return rows


def build_inventory(
    *,
    pdf_path: Path,
    chunks_path: Path,
    checklist_path: Path,
    expected_sha256: str = EXPECTED_BSA_PDF_SHA256,
) -> tuple[CorpusInventoryReport, list[dict[str, Any]], list[dict[str, str]]]:
    """Read-only inventory and integrity check of PDF, JSONL chunks, and Markdown checklist."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Source PDF missing: {pdf_path}")
    pdf_hash = _compute_sha256(pdf_path)

    chunks = [
        json.loads(line)
        for line in chunks_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    checklist_rows = parse_checklist_rows(checklist_path)

    seen_cids: set[str] = set()
    dup_cids: list[str] = []
    missing_sec: list[str] = []
    missing_urls: list[str] = []
    bad_hashes: list[str] = []
    sec_to_chunks: dict[str, list[str]] = defaultdict(list)

    for ch in chunks:
        cid = str(ch.get("chunk_id") or "").strip()
        if cid in seen_cids:
            dup_cids.append(cid)
        seen_cids.add(cid)

        sec = str(ch.get("section_number") or "").strip()
        if not sec:
            missing_sec.append(cid or "<unknown>")
        else:
            sec_to_chunks[sec].append(cid)

        if not str(ch.get("source_url") or "").strip():
            missing_urls.append(cid or "<unknown>")

        sh = str(ch.get("source_hash") or "").strip().lower()
        if not re.match(r"^[0-9a-f]{64}$", sh) or sh != pdf_hash:
            bad_hashes.append(cid or "<unknown>")

    cl_chunk_ids: set[str] = set()
    for row in checklist_rows:
        for raw_cid in row["chunk_ids_raw"].split(","):
            cleaned = raw_cid.strip().strip("`")
            if cleaned:
                cl_chunk_ids.add(cleaned)

    unmapped = sorted(seen_cids - cl_chunk_ids)
    phantom = sorted(cl_chunk_ids - seen_cids)
    one_to_many = {k: v for k, v in sec_to_chunks.items() if len(v) > 1}

    report = CorpusInventoryReport(
        total_chunks=len(chunks),
        unique_chunk_ids=len(seen_cids),
        duplicate_chunk_ids=dup_cids,
        total_checklist_entries=len(checklist_rows),
        unique_statutory_sections=len(sec_to_chunks),
        missing_section_identifiers=missing_sec,
        missing_source_references=missing_urls,
        missing_or_invalid_source_hashes=bad_hashes,
        unmapped_chunks=unmapped,
        phantom_checklist_chunks=phantom,
        one_to_many_sections=one_to_many,
        pdf_sha256=pdf_hash,
        pdf_sha256_matches_expected=(pdf_hash == expected_sha256),
    )
    return report, chunks, checklist_rows


def run_offline_audit(
    *,
    pdf_path: Path,
    meta_path: Path,
    chunks_path: Path,
    checklist_path: Path,
    operative_text_path: Path | None,
    audit_timestamp: str | None = None,
) -> dict[str, Any]:
    """Compare all 172 checklist entries against offline PDF operative text without auto-promoting."""
    ts = audit_timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    inventory, chunks, checklist_rows = build_inventory(
        pdf_path=pdf_path,
        chunks_path=chunks_path,
        checklist_path=checklist_path,
    )

    chunks_by_id = {c["chunk_id"]: c for c in chunks}
    op_available = operative_text_path is not None and operative_text_path.is_file()
    op_norm = (
        _normalize_for_comparison(operative_text_path.read_text(encoding="utf-8"))
        if op_available and operative_text_path is not None
        else ""
    )

    discrepancies: list[DiscrepancyRecord] = []
    entries: list[ChecklistEvidenceEntry] = []
    outcome_counts: dict[str, int] = defaultdict(int)
    disc_counter = 1

    for row in checklist_rows:
        sec_id = row["section_identifier"]
        cids = tuple(c.strip().strip("`") for c in row["chunk_ids_raw"].split(",") if c.strip())
        entry_discs: list[DiscrepancyRecord] = []
        questions: list[str] = [
            "Confirm whether any amending Act or Gazette corrigendum modified this provision after 2025-10-06."
        ]

        if not op_available:
            outcome: ComparisonOutcome = "source_unavailable"
        else:
            all_match = True
            for cid in cids:
                ch = chunks_by_id.get(cid)
                if ch is None:
                    all_match = False
                    outcome = "missing_text"
                    break
                stripped = _strip_synthetic_chunk_prefix(ch["chunk_text"])
                norm_chunk = re.sub(r"\s+", " ", stripped).strip()
                if norm_chunk not in op_norm:
                    all_match = False
                    if sec_id == "143" and "examination-in-chief" in norm_chunk:
                        d = DiscrepancyRecord(
                            discrepancy_id=f"BSA-DISC-{disc_counter:03d}",
                            section_identifier=sec_id,
                            chunk_id=cid,
                            category="incorrect_punctuation",
                            description=(
                                "Section 143(2) raw PDF line-wrap 'examination -in-\\nchief' was "
                                "normalized to 'examination-in-chief' during Phase 3C.2A.6 offline extraction."
                            ),
                            status="awaiting_legal_confirmation",
                            reported_by_role="Automated Offline Comparison",
                            reported_date=ts[:10],
                        )
                        disc_counter += 1
                        entry_discs.append(d)
                        discrepancies.append(d)
                        questions.append(
                            "Confirm that joining PDF line-wrap 'examination -in-chief' -> 'examination-in-chief' "
                            "matches the official Gazette text of Section 143(2)."
                        )
                        outcome = "text_mismatch"
                    else:
                        d = DiscrepancyRecord(
                            discrepancy_id=f"BSA-DISC-{disc_counter:03d}",
                            section_identifier=sec_id,
                            chunk_id=cid,
                            category="extraction_error",
                            description=f"Chunk {cid} did not match normalized operative PDF text.",
                            status="requires_source_correction",
                            reported_by_role="Automated Offline Comparison",
                            reported_date=ts[:10],
                        )
                        disc_counter += 1
                        entry_discs.append(d)
                        discrepancies.append(d)
                        outcome = "text_mismatch"
                    break
            if all_match:
                outcome = "verified_match"

        if sec_id in {"63", "SCHEDULE_PART_A", "SCHEDULE_PART_B"}:
            questions.append(
                "Verify electronic-record admissibility wording and Schedule Certificate Parts A & B "
                "layout/fields against the official India Code PDF."
            )

        # Strictly keep review_status at pending_review; automated comparison NEVER promotes.
        review_rec = validate_review_record(
            HumanReviewRecord(
                section_identifier=sec_id,
                chunk_ids=cids,
                source_page_references=row["page_range"],
                source_document_hash=inventory.pdf_sha256,
                review_status="pending_review",
                discrepancy_records=tuple(entry_discs),
                reviewer_sign_off=False,
            )
        )

        outcome_counts[outcome] += 1
        entries.append(
            ChecklistEvidenceEntry(
                checklist_entry_id=f"BSA_CL_{sec_id}",
                statutory_section=sec_id,
                section_heading=row["heading"],
                source_page_references=row["page_range"],
                related_chunk_ids=cids,
                official_source_url=str(meta.get("source_url") or OFFICIAL_INDIACODE_PORTAL_URL),
                source_document_id=str(meta.get("document_id") or "bsa_2023_act47"),
                source_date=str(meta.get("source_version") or "as_on_2025-10-06"),
                source_hash=inventory.pdf_sha256,
                automated_comparison_outcome=outcome,
                currency_status="currency_unconfirmed",
                discrepancy_references=tuple(d.discrepancy_id for d in entry_discs),
                human_reviewer_requirement=(
                    "Qualified Indian legal reviewer must verify against live India Code / eGazette "
                    "and complete explicit sign-off via bsa_review.transition_review_status()."
                ),
                verification_timestamp=ts,
                outstanding_questions=tuple(questions),
                review_record=review_rec,
            )
        )

    return {
        "audit_metadata": {
            "phase": "3C.3",
            "audit_timestamp": ts,
            "source_portal_url": OFFICIAL_INDIACODE_PORTAL_URL,
            "commencement_reference": OFFICIAL_COMMENCEMENT_REF,
            "source_pdf_version": str(meta.get("source_version") or "as_on_2025-10-06"),
            "currency_status": "currency_unconfirmed",
            "legal_verification_status": "NOT_LEGALLY_VERIFIED",
            "production_readiness_status": "NOT_PRODUCTION_READY",
        },
        "inventory": inventory.model_dump(mode="json"),
        "comparison_summary": dict(outcome_counts),
        "discrepancy_count": len(discrepancies),
        "discrepancies": [d.model_dump(mode="json") for d in discrepancies],
        "entries": [e.model_dump(mode="json") for e in entries],
    }
