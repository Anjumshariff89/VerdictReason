"""Phase 3C: Authoritative BSA/IEA statutory source validation and section-aware chunking."""

from __future__ import annotations

from datetime import date
import hashlib
from pathlib import Path
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ExtractionMethod = Literal["native_pdf", "html", "ocr", "manual_transcription", "other"]
VerificationStatus = Literal["pending_review", "human_verified", "rejected"]
DocumentType = Literal[
    "bsa_statutory_text",
    "historical_iea_statutory_text",
    "judicial_decision",
    "secondary_legal_commentary",
]
SourceAuthority = Literal[
    "India Code",
    "Ministry of Home Affairs",
    "Official Gazette of India",
    "Other Official Government Publication",
]

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SECTION_HEADER_RE = re.compile(
    r"(?m)^(?:Section\s+(\d+[A-Za-z]?)\s*[.:\-–—]?\s*(.*)|(\d+[A-Za-z]?)\.\s+([A-Z][^\n]{2,140})|(THE\s+SCHEDULE)\b(.*))$"
)
_SUBSECTION_RE = re.compile(r"(?m)(?=^\s*\(\d+\)\s+)")
_MISSING_PAGE_RE = re.compile(r"\[(?:MISSING\s+PAGE|PAGE\s+MISSING|ILLEGIBLE)[^\]]*\]", re.IGNORECASE)
_PAGE_MARKER_RE = re.compile(r"\[PAGE\s+(\d+)\]")


def _validate_iso(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not _ISO_DATE_RE.match(cleaned):
        raise ValueError(f"{field_name} must be ISO 8601 YYYY-MM-DD")
    date.fromisoformat(cleaned)
    return cleaned


def compute_sha256(source: bytes | Path) -> str:
    """Compute deterministic lowercase SHA-256 hex digest of bytes or file."""
    h = hashlib.sha256()
    if isinstance(source, Path):
        with source.open("rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                h.update(block)
    else:
        h.update(source)
    return h.hexdigest()


class StatutorySourceMetadata(BaseModel):
    """Provenance and verification metadata for an authoritative statutory source."""

    document_id: str = Field(..., min_length=1)
    document_type: DocumentType
    document_title: str = Field(..., min_length=1)
    act_name: str = Field(..., min_length=1)
    act_abbreviation: str = Field(..., min_length=1)
    source_authority: SourceAuthority
    source_url: str = Field(..., min_length=8)
    publication_date: str
    enactment_date: str
    commencement_date: str
    effective_date: str
    retrieval_date: str
    source_version: str = Field(..., min_length=1)
    source_hash: str
    original_format: str = Field(..., min_length=1)
    extraction_method: ExtractionMethod
    verification_status: VerificationStatus = "pending_review"
    source_verification_status: str | None = None

    @field_validator(
        "document_id",
        "document_title",
        "act_name",
        "act_abbreviation",
        "source_version",
        "original_format",
    )
    @classmethod
    def _non_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Metadata string field must not be blank")
        return v.strip()

    @field_validator("source_url")
    @classmethod
    def _valid_url(cls, v: str) -> str:
        cleaned = v.strip()
        if not (cleaned.startswith("https://") or cleaned.startswith("http://")):
            raise ValueError("source_url must start with http:// or https://")
        return cleaned

    @field_validator(
        "publication_date",
        "enactment_date",
        "commencement_date",
        "effective_date",
        "retrieval_date",
    )
    @classmethod
    def _valid_dates(cls, v: str, info) -> str:
        return _validate_iso(v, info.field_name)

    @field_validator("source_hash")
    @classmethod
    def _valid_sha256(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if not _SHA256_RE.match(cleaned):
            raise ValueError("source_hash must be a 64-character lowercase SHA-256 hex digest")
        return cleaned

    @model_validator(mode="after")
    def _enforce_ocr_review_gate(self) -> "StatutorySourceMetadata":
        if self.extraction_method == "ocr" and self.verification_status == "human_verified":
            raise ValueError(
                "OCR-derived text must remain pending_review until verified against the original source"
            )
        return self


class StatutoryChunk(BaseModel):
    """Section-aware statutory chunk with full source-to-chunk provenance."""

    chunk_id: str
    chunk_index: int
    document_id: str
    document_type: DocumentType
    act_name: str
    act_abbreviation: str
    section_number: str
    section_title: str
    parent_section_id: str
    source_url: str
    source_authority: SourceAuthority
    publication_date: str
    enactment_date: str
    commencement_date: str
    effective_date: str
    source_version: str
    source_hash: str
    extraction_method: ExtractionMethod
    verification_status: VerificationStatus
    chunk_text: str
    page_start: int | None = None
    page_end: int | None = None
    is_continuation: bool = False
    soft_limit_exception: dict[str, Any] | None = None
    extraction_warnings: list[str] = Field(default_factory=list)


def detect_extraction_warnings(text: str) -> list[str]:
    """Detect missing-page markers, illegible spans, or empty text."""
    warnings: list[str] = []
    if not text or not text.strip():
        return ["empty_extracted_text"]
    for m in _MISSING_PAGE_RE.finditer(text):
        warnings.append(f"extraction_marker:{m.group(0)}")
    if "\ufffd" in text:
        warnings.append("unicode_replacement_character_detected")
    return warnings


def _split_large_section(body: str, max_chars: int = 1800) -> list[str]:
    """Split only at subsection boundaries without truncating provisos/explanations."""
    if len(body) <= max_chars:
        return [body.strip()]
    parts = [p.strip() for p in _SUBSECTION_RE.split(body) if p.strip()]
    if len(parts) <= 1:
        return [body.strip()]
    grouped: list[str] = []
    current = ""
    for part in parts:
        if current and len(current) + len(part) + 1 > max_chars:
            grouped.append(current.strip())
            current = part
        else:
            current = f"{current}\n{part}".strip() if current else part
    if current:
        grouped.append(current.strip())
    return grouped


def _clean_chunk_text(raw_part: str) -> str:
    """Remove [PAGE N] markers, page-header numbers, IndiaCode watermarks, and Sec 143 wrap."""
    cleaned = re.sub(r"(?m)^\[PAGE\s+\d+\]\s*\n(?:\d{1,3}[ \t]*(?:\n|$))?", "", raw_part)
    cleaned = re.sub(r"\[PAGE\s+\d+\]", "", cleaned)
    cleaned = re.sub(r"(?m)[ \t]*\bIndiaCode\b[ \t]*(?:\n|$)", "\n", cleaned)
    cleaned = re.sub(r"\bexamination\s*-in-\s*\n\s*chief\b", "examination-in-chief", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _extract_official_section_title(
    body: str,
    fallback_line: str,
    *,
    strict: bool = False,
) -> str:
    """Extract only the official section heading before the em-dash/clause separator."""
    head_block = " ".join(body.splitlines()[:3])
    m = re.match(r"^\s*\d+[A-Za-z]?\.\s+(.+?)\s*\.\s*(?:—|––|--)", head_block)
    if m:
        return re.sub(r"\s+", " ", m.group(1)).strip()
    m_sub = re.match(r"^\s*\d+[A-Za-z]?\.\s+([^.\n]+)\.\s*\(\d+\)", head_block)
    if m_sub:
        return re.sub(r"\s+", " ", m_sub.group(1)).strip()
    m_plain = re.match(r"^\s*Section\s+\d+[A-Za-z]?\s*[.:\-–—]+\s*([^\n]+)", head_block)
    if m_plain:
        return re.sub(r"\s+", " ", m_plain.group(1)).strip(" .")
    if strict:
        raise ValueError(f"Could not reliably extract official section title from: {head_block[:80]!r}")
    return re.sub(r"\s+", " ", fallback_line).strip()


def _page_range_for_span(
    page_positions: list[tuple[int, int]],
    span_start: int,
    span_end: int,
) -> tuple[int | None, int | None]:
    if not page_positions:
        return None, None
    active_start: int | None = None
    inside: list[int] = []
    for pos, pno in page_positions:
        if pos <= span_start:
            active_start = pno
        elif pos < span_end:
            inside.append(pno)
        else:
            break
    all_pages = ([active_start] if active_start is not None else []) + inside
    if not all_pages:
        return None, None
    return min(all_pages), max(all_pages)


def _split_schedule_parts(body: str) -> list[tuple[str, str, str]]:
    """Split THE SCHEDULE into PART A and PART B while preserving header context."""
    part_matches = list(re.finditer(r"(?m)^PART\s+([A-Z])\b", body))
    if len(part_matches) < 2:
        return [("SCHEDULE", "THE SCHEDULE [See section 63(4)(c)]", body)]
    header_prefix = body[: part_matches[0].start()].strip()
    out: list[tuple[str, str, str]] = []
    for idx, pm in enumerate(part_matches):
        part_letter = pm.group(1)
        p_start = pm.start()
        p_end = part_matches[idx + 1].start() if idx + 1 < len(part_matches) else len(body)
        part_body = body[p_start:p_end].strip()
        full_part = f"{header_prefix}\n{part_body}".strip() if idx == 0 and header_prefix else f"[THE SCHEDULE — See section 63(4)(c)]\n{part_body}".strip()
        out.append(
            (
                f"SCHEDULE_PART_{part_letter}",
                f"THE SCHEDULE [See section 63(4)(c)] — CERTIFICATE PART {part_letter}",
                full_part,
            )
        )
    return out


def chunk_statutory_text(
    text: str,
    metadata: StatutorySourceMetadata,
    *,
    max_chars: int = 1800,
    require_page_provenance: bool = False,
) -> list[StatutoryChunk]:
    """Split statutory text at section/subsection boundaries with deterministic IDs."""
    warnings = detect_extraction_warnings(text)
    page_positions = [(m.start(), int(m.group(1))) for m in _PAGE_MARKER_RE.finditer(text)]
    has_markers = bool(page_positions)

    matches = list(_SECTION_HEADER_RE.finditer(text))
    sections: list[tuple[str, str, str, int, int]] = []

    if not matches:
        sections.append(("PREAMBLE", metadata.document_title, text.strip(), 0, len(text)))
    else:
        for idx, m in enumerate(matches):
            start = m.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
            trailing_page = re.search(
                r"(?:\n|^)\[PAGE\s+\d+\]\s*\n(?:\d{1,3}[ \t]*\n?)?\s*$",
                text[start:end],
            )
            if trailing_page:
                end = start + trailing_page.start()
            body = text[start:end].strip()
            if not body:
                continue
            if m.group(5):
                for s_num, s_title, s_body in _split_schedule_parts(body):
                    rel_idx = body.find(f"PART {s_num[-1]}") if "PART_" in s_num else 0
                    s_start = start + max(0, rel_idx)
                    s_end = end
                    if "PART_A" in s_num and "PART B" in body:
                        s_end = start + body.find("PART B")
                    sections.append((s_num, s_title, s_body, s_start, s_end))
            else:
                sec_num = (m.group(1) or m.group(3) or "").strip()
                fallback_title = (m.group(2) or m.group(4) or "").strip()
                sec_title = _extract_official_section_title(
                    body,
                    fallback_title,
                    strict=require_page_provenance,
                )
                sections.append((sec_num, sec_title, body, start, end))

    chunks: list[StatutoryChunk] = []
    seen_ids: set[str] = set()
    chunk_counter = 0

    for sec_num, sec_title, body, sec_start, sec_end in sections:
        parent_id = (
            f"{metadata.act_abbreviation}_63(4)(c)"
            if sec_num.startswith("SCHEDULE")
            else f"{metadata.act_abbreviation}_{sec_num}"
        )
        sub_parts = _split_large_section(body, max_chars=max_chars)
        search_cursor = sec_start
        for sub_idx, raw_part in enumerate(sub_parts):
            chunk_id = f"{metadata.document_id}__{metadata.source_version}__sec_{sec_num}__part_{sub_idx}"
            if chunk_id in seen_ids:
                raise ValueError(f"Duplicate deterministic chunk_id detected: {chunk_id}")
            seen_ids.add(chunk_id)

            # Locate exact span of this part inside original text for accurate page provenance
            anchor = raw_part[:60]
            found_at = text.find(anchor, search_cursor, sec_end)
            if found_at == -1:
                found_at = search_cursor
            part_start = found_at
            part_end = min(sec_end, found_at + len(raw_part))
            search_cursor = part_end

            p_start, p_end = _page_range_for_span(page_positions, part_start, part_end)
            if (require_page_provenance or has_markers) and (
                p_start is None or p_end is None or p_start > p_end
            ):
                raise ValueError(
                    f"Unresolved or invalid page provenance for chunk {chunk_id}: ({p_start}, {p_end})"
                )

            cleaned_part = _clean_chunk_text(raw_part)
            is_cont = sub_idx > 0
            if is_cont:
                cleaned_part = f"[Section {sec_num} — {sec_title} (continued)]\n{cleaned_part}"

            soft_exc: dict[str, Any] | None = None
            if len(cleaned_part) > max_chars:
                exc_class = (
                    "indivisible_certificate_form"
                    if sec_num.startswith("SCHEDULE")
                    else "multi_clause_or_illustration_provision"
                )
                soft_exc = {
                    "chunk_id": chunk_id,
                    "char_count": len(cleaned_part),
                    "section_identifier": parent_id,
                    "reason": (
                        "Retained complete logical statutory unit without mid-clause or mid-form truncation."
                    ),
                    "exception_classification": exc_class,
                }

            chunks.append(
                StatutoryChunk(
                    chunk_id=chunk_id,
                    chunk_index=chunk_counter,
                    document_id=metadata.document_id,
                    document_type=metadata.document_type,
                    act_name=metadata.act_name,
                    act_abbreviation=metadata.act_abbreviation,
                    section_number=sec_num,
                    section_title=sec_title or f"Section {sec_num}",
                    parent_section_id=parent_id,
                    source_url=metadata.source_url,
                    source_authority=metadata.source_authority,
                    publication_date=metadata.publication_date,
                    enactment_date=metadata.enactment_date,
                    commencement_date=metadata.commencement_date,
                    effective_date=metadata.effective_date,
                    source_version=metadata.source_version,
                    source_hash=metadata.source_hash,
                    extraction_method=metadata.extraction_method,
                    verification_status=metadata.verification_status,
                    chunk_text=cleaned_part,
                    page_start=p_start,
                    page_end=p_end,
                    is_continuation=is_cont,
                    soft_limit_exception=soft_exc,
                    extraction_warnings=list(warnings),
                )
            )
            chunk_counter += 1

    return chunks


def validate_statutory_extraction(
    operative_text: str,
    *,
    expected_section_range: range = range(1, 171),
) -> dict[str, object]:
    """Validate section/chapter completeness, ordering, schedule, and anomalies."""
    sec_matches = re.findall(r"(?m)^(\d{1,3})\.\s+[A-Z]", operative_text)
    found_nums = [int(n) for n in sec_matches]
    expected_set = set(expected_section_range)
    found_set = set(found_nums)

    missing = sorted(expected_set - found_set)
    duplicates = sorted({n for n in found_nums if found_nums.count(n) > 1})
    in_order = found_nums == sorted(found_nums)

    chapters = re.findall(r"(?m)^CHAPTER\s+([IVX]+)\b", operative_text)
    has_schedule = bool(re.search(r"(?m)^THE\s+SCHEDULE\b", operative_text))
    has_part_a = bool(re.search(r"(?m)^PART\s+A\b", operative_text))
    has_part_b = bool(re.search(r"(?m)^PART\s+B\b", operative_text))

    anomalies = detect_extraction_warnings(operative_text)
    watermark_count = len(re.findall(r"\bIndiaCode\b", operative_text))
    if watermark_count:
        anomalies.append(f"indiacode_watermark_occurrences:{watermark_count}")
    if "\u00ad" in operative_text:
        anomalies.append("soft_hyphen_characters_detected")

    return {
        "sections_detected_count": len(found_nums),
        "unique_sections_count": len(found_set),
        "missing_sections": missing,
        "duplicate_sections": duplicates,
        "sections_in_order": in_order,
        "chapters_detected": chapters,
        "has_schedule": has_schedule,
        "has_schedule_part_a": has_part_a,
        "has_schedule_part_b": has_part_b,
        "anomalies": anomalies,
    }
