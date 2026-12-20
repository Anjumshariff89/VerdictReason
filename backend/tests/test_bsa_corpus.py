"""Phase 3C tests: BSA source validation, section-aware chunking, offline ingestion, critic, and eval."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from eval.bsa_metrics import (
    ndcg_at_k,
    precision_at_k,
    provenance_completeness,
    recall_at_k,
    reciprocal_rank,
)
from src.bsa_corpus import (
    StatutorySourceMetadata,
    chunk_statutory_text,
    compute_sha256,
    detect_extraction_warnings,
)
from src.bsa_ingest import run_offline_ingestion
from src.evidence_critic import evaluate_coverage
from src.statutory_resolver import StatutoryResolverResult


def _valid_meta(source_hash: str, **overrides) -> dict:
    base = {
        "document_id": "bsa_2023_official",
        "document_type": "bsa_statutory_text",
        "document_title": "The Bharatiya Sakshya Adhiniyam, 2023",
        "act_name": "Bharatiya Sakshya Adhiniyam, 2023",
        "act_abbreviation": "BSA",
        "source_authority": "India Code",
        "source_url": "https://www.indiacode.nic.in/handle/123456789/20063",
        "publication_date": "2023-12-25",
        "enactment_date": "2023-12-25",
        "commencement_date": "2024-07-01",
        "effective_date": "2024-07-01",
        "retrieval_date": "2026-12-19",
        "source_version": "v1.0",
        "source_hash": source_hash,
        "original_format": "txt",
        "extraction_method": "html",
        "verification_status": "pending_review",
    }
    base.update(overrides)
    return base


def test_source_validation_ocr_gate_and_warnings() -> None:
    sample = b"Section 63. Admissibility of electronic records.\n[MISSING PAGE 12]\n"
    h = compute_sha256(sample)

    # OCR cannot be marked human_verified directly
    with pytest.raises(ValidationError):
        StatutorySourceMetadata.model_validate(
            _valid_meta(h, extraction_method="ocr", verification_status="human_verified")
        )

    # Invalid URL rejected
    with pytest.raises(ValidationError):
        StatutorySourceMetadata.model_validate(_valid_meta(h, source_url="ftp://invalid"))

    warnings = detect_extraction_warnings(sample.decode("utf-8"))
    assert any("MISSING PAGE 12" in w for w in warnings)


def test_section_aware_chunking_preserves_provisos_and_deterministic_ids() -> None:
    text = (
        "61. Electronic or digital record.\n"
        "(1) Nothing in the Adhiniyam shall apply to deny admissibility.\n"
        "Provided that electronic records satisfy conditions.\n"
        "Explanation.— For the purposes of this section, hash value applies.\n"
        "63. Admissibility of electronic records.\n"
        "(1) Notwithstanding anything contained in this Adhiniyam...\n"
    )
    meta = StatutorySourceMetadata.model_validate(_valid_meta(compute_sha256(text.encode("utf-8"))))
    chunks_a = chunk_statutory_text(text, meta)
    chunks_b = chunk_statutory_text(text, meta)

    assert len(chunks_a) == 2
    assert chunks_a[0].chunk_id == "bsa_2023_official__v1.0__sec_61__part_0"
    assert chunks_a[1].chunk_id == "bsa_2023_official__v1.0__sec_63__part_0"
    assert [c.chunk_id for c in chunks_a] == [c.chunk_id for c in chunks_b]
    assert "Provided that" in chunks_a[0].chunk_text
    assert "Explanation." in chunks_a[0].chunk_text
    assert chunks_a[0].parent_section_id == "BSA_61"


def test_offline_ingestion_dry_run_confirmation_and_idempotency(tmp_path: Path) -> None:
    src_file = tmp_path / "bsa_sample.txt"
    src_file.write_text("63. Admissibility of electronic records.\n(1) Synthetic test text.\n", encoding="utf-8")
    meta_file = tmp_path / "bsa_sample.meta.json"
    meta_file.write_text(json.dumps(_valid_meta(compute_sha256(src_file))), encoding="utf-8")
    out_dir = tmp_path / "offline_out"

    # Dry run writes nothing
    dry = run_offline_ingestion(src_file, meta_file, output_dir=out_dir, dry_run=True, confirm_ingestion=True)
    assert dry.wrote_artifacts is False
    assert not out_dir.exists()

    # Confirmed offline ingestion writes JSONL + manifest
    first = run_offline_ingestion(src_file, meta_file, output_dir=out_dir, dry_run=False, confirm_ingestion=True)
    assert first.wrote_artifacts is True
    assert first.chunk_count == 1
    assert first.pending_review_count == 1
    assert (out_dir / "manifest.json").is_file()

    # Repeated ingestion detects duplicate and does not overwrite
    second = run_offline_ingestion(src_file, meta_file, output_dir=out_dir, dry_run=False, confirm_ingestion=True)
    assert second.duplicate_detected is True
    assert second.wrote_artifacts is False


def test_source_aware_evidence_critic_separates_verified_statutory_vs_judicial() -> None:
    resolver_bsa = StatutoryResolverResult(
        detected_sections=["BSA 63"],
        normalized_ids=["BSA_63"],
        current_ids=["BSA_63"],
        status="ok",
        data_version="0.0.0-unpopulated",
    )
    # Unverified pending_review statutory chunk must not count as verified support
    pending_only = [
        {
            "case_id": "bsa_2023_official",
            "document_type": "bsa_statutory_text",
            "verification_status": "pending_review",
            "chunk_text": "63. Admissibility of electronic records.",
            "rrf_score": 0.035,
        }
    ]
    cov_pending = evaluate_coverage("Explain BSA 63", pending_only, resolver_bsa)
    assert cov_pending.coverage_status == "insufficient"
    assert cov_pending.reason == "unverified_passages_only"

    # Verified statutory chunk satisfies statutory-only query
    verified_stat = [
        {
            "case_id": "bsa_2023_official",
            "case_title": "BSA 2023",
            "document_type": "bsa_statutory_text",
            "verification_status": "human_verified",
            "reviewer_sign_off": True,
            "chunk_text": "63. Admissibility of electronic records BSA 63.",
            "rrf_score": 0.035,
        },
        {
            "case_id": "bsa_2023_official_2",
            "case_title": "BSA 2023 Sec 61",
            "document_type": "bsa_statutory_text",
            "verification_status": "human_verified",
            "reviewer_sign_off": True,
            "chunk_text": "61. Electronic or digital record BSA.",
            "rrf_score": 0.025,
        },
    ]
    cov_stat = evaluate_coverage("Explain BSA 63", verified_stat, resolver_bsa)
    assert cov_stat.coverage_status == "sufficient"

    # Case-law query with only statutory text flags missing judicial support
    cov_need_case = evaluate_coverage("How have courts interpreted BSA 63 in bail orders?", verified_stat, resolver_bsa)
    assert cov_need_case.coverage_status == "weak"
    assert cov_need_case.reason == "missing_judicial_case_support"


def test_bsa_corpus_eval_scaffolding_and_metrics() -> None:
    eval_path = Path(__file__).resolve().parents[1] / "eval" / "eval_bsa_corpus.v1.jsonl"
    rows = [json.loads(line) for line in eval_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(rows) == 12
    assert all(r["ground_truth_status"] == "scaffolding_official_corpus_unavailable" for r in rows)

    assert recall_at_k(["c1", "c2", "c3"], {"c2", "c4"}, 5) == 0.5
    assert precision_at_k(["c1", "c2"], {"c2"}, 5) == 0.5
    assert reciprocal_rank(["c1", "c2"], {"c2"}) == 0.5
    assert ndcg_at_k(["c2", "c1"], {"c2"}, 5) == 1.0
    assert provenance_completeness([{"document_id": "d", "chunk_id": "c", "source_url": "https://x", "source_hash": "a"*64, "source_version": "v1", "verification_status": "pending_review"}]) == 1.0


def test_phase3c2a4_provenance_noise_continuation_hyphen_and_schedule() -> None:
    text = (
        "[PAGE 10]\n10\n"
        "1. Short title.—(1) This Act may be called BSA.\n"
        "IndiaCode\n"
        "[PAGE 11]\n11\n"
        "2. Definitions.\n(1) " + ("A" * 1000) + "\n"
        "(2) " + ("B" * 1000) + "\n"
        "IndiaCode\n"
        "143. Order of examinations.—(1) Shall be called his examination-in-\nchief.\n"
        "Published on IndiaCode portal for reference.\n"
        "[PAGE 52]\n52\n"
        "THE SCHEDULE\n[See section 63(4)(c)]\nCERTIFICATE\nPART A\n(To be filled by the Party)\n"
        "[PAGE 53]\n53\n"
        "PART B\n(To be filled by the Expert)\n"
    )
    meta = StatutorySourceMetadata.model_validate(_valid_meta(compute_sha256(text.encode("utf-8"))))
    chunks = chunk_statutory_text(text, meta, max_chars=1800, require_page_provenance=True)

    # Every chunk has valid page_start <= page_end
    assert all(c.page_start is not None and c.page_end is not None and c.page_start <= c.page_end for c in chunks)
    # Section 1 on page 10
    assert chunks[0].page_start == 10 and chunks[0].page_end == 10
    # Continuation chunk has heading & is_continuation=True
    cont = [c for c in chunks if c.is_continuation]
    assert len(cont) == 1
    assert cont[0].chunk_text.startswith("[Section 2 — Definitions (continued)]")
    assert "(1)" not in cont[0].chunk_text.splitlines()[0]
    # Noise removed, legitimate mid-sentence IndiaCode preserved, Sec 143 fixed
    sec143 = [c for c in chunks if c.section_number == "143"][0]
    assert "examination-in-chief" in sec143.chunk_text
    assert "IndiaCode portal" in sec143.chunk_text
    assert all("[PAGE " not in c.chunk_text for c in chunks)
    # Schedule split into PART A (52-53) and PART B (53)
    part_a = [c for c in chunks if c.section_number == "SCHEDULE_PART_A"][0]
    part_b = [c for c in chunks if c.section_number == "SCHEDULE_PART_B"][0]
    assert part_a.parent_section_id == "BSA_63(4)(c)"
    assert part_a.page_start == 52 and part_a.page_end == 53
    assert part_b.page_start == 53 and part_b.page_end == 53
    assert all(c.verification_status == "pending_review" for c in chunks)

    # Missing page provenance raises ValueError when required
    with pytest.raises(ValueError, match="Unresolved or invalid page provenance"):
        chunk_statutory_text("1. Short title.—Text.", meta, require_page_provenance=True)


def test_phase3c2a6_sec143_hyphen_titles_exceptions_and_determinism(tmp_path: Path) -> None:
    from src.bsa_corpus import _clean_chunk_text, _extract_official_section_title

    # 1. Exact Section 143 raw defect ("examination -in-\nchief") fixed; other hyphenated terms preserved
    raw_143 = (
        "143. Order of examinations.—(1) Witnesses shall be first examined-in-chief, "
        "then cross-examined, then re-examined.\n"
        "(2) The examination -in-\nchief and cross-examination must relate to relevant facts."
    )
    cleaned_143 = _clean_chunk_text(raw_143)
    assert "examination-in-chief" in cleaned_143
    assert "examination -in-\nchief" not in cleaned_143
    assert "cross-examination" in cleaned_143
    assert "re-examined" in cleaned_143
    assert _clean_chunk_text(cleaned_143) == cleaned_143  # idempotent

    # 2. Official section title extraction separates opening clause
    assert (
        _extract_official_section_title(
            "19. Proof of admissions against persons making them, and by or on their behalf .—Admissions are relevant",
            "",
            strict=True,
        )
        == "Proof of admissions against persons making them, and by or on their behalf"
    )
    with pytest.raises(ValueError, match="Could not reliably extract official section title"):
        _extract_official_section_title("19. Missing em dash separator", "", strict=True)

    # 3. Soft-limit exception metadata and deterministic regeneration in tmp_path
    src_file = tmp_path / "sample.txt"
    long_body = (
        "[PAGE 10]\n10\n"
        "2. Definitions.—(1) " + ("A" * 80 + "\n") * 24 + "\n"
        "(2) " + ("B" * 80 + "\n") * 24 + "\n"
        "143. Order of examinations.—(1) cross-examination and examination -in-\nchief.\n"
    )
    src_file.write_text(long_body, encoding="utf-8")
    meta_file = tmp_path / "sample.meta.json"
    meta_file.write_text(json.dumps(_valid_meta(compute_sha256(src_file))), encoding="utf-8")

    out1 = tmp_path / "run1"
    out2 = tmp_path / "run2"
    r1 = run_offline_ingestion(src_file, meta_file, output_dir=out1, dry_run=False, confirm_ingestion=True)
    r2 = run_offline_ingestion(src_file, meta_file, output_dir=out2, dry_run=False, confirm_ingestion=True)

    assert [c.model_dump() for c in (r1.chunks or [])] == [c.model_dump() for c in (r2.chunks or [])]
    oversized = [c for c in (r1.chunks or []) if c.soft_limit_exception is not None]
    assert len(oversized) >= 1
    assert oversized[0].soft_limit_exception["section_identifier"] == "BSA_2"
    assert oversized[0].soft_limit_exception["exception_classification"] == "multi_clause_or_illustration_provision"
    assert all(c.verification_status == "pending_review" for c in (r1.chunks or []))
