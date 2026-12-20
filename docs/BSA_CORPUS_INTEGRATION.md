# VerdictReason BSA Corpus Integration & Evaluation Architecture

> **Disclaimer:** VerdictReason's retrieval of statutory material does not itself establish legal correctness or replace authoritative source verification and human legal review.

---

## 1. Official Source Provenance
- **Source hierarchy:** (1) India Code, (2) Ministry of Home Affairs, (3) Official Gazette of India, (4) Other Official Government Publications.
- **Current status:** No official BSA 2023 statutory text artifact is stored in the repository yet; Phase 3C provides the verified offline ingestion, chunking, critic, and evaluation infrastructure.

## 2. Source Acquisition and Validation
- `StatutorySourceMetadata` (`backend/src/bsa_corpus.py`) validates `document_id`, `document_type`, `document_title`, `act_name`, `act_abbreviation`, `source_authority`, `source_url`, ISO `publication_date`/`enactment_date`/`commencement_date`/`effective_date`/`retrieval_date`, `source_version`, SHA-256 `source_hash`, `original_format`, `extraction_method`, and `verification_status`.

## 3. Extraction and OCR Limitations
- `extraction_method` (`native_pdf`, `html`, `ocr`, `manual_transcription`, `other`) is tracked separately from `verification_status` (`pending_review`, `human_verified`, `rejected`).
- OCR-derived text is blocked from `human_verified` until human review against the original document; `detect_extraction_warnings()` flags `[MISSING PAGE ...]`, `[ILLEGIBLE]`, and replacement characters.

## 4. Data Model
- `backend/sql/bsa_corpus_proposed.sql` defines a proposed additive `statutory_corpus_chunks` table (not executed on live Supabase) separate from `bail_judgment_chunks`.

## 5. Chunking Strategy
- `chunk_statutory_text()` preserves section headers, subsection boundaries (`(1)`, `(2)`), provisos (`Provided that`), and explanations (`Explanation`) with deterministic `chunk_id`s (`{document_id}__{source_version}__sec_{sec}__part_{idx}`).

## 6. Verification Workflow
- Only `human_verified` chunks may serve as authoritative statutory support; `pending_review` and `rejected` chunks are excluded by `is_passage_verified()` in `backend/src/evidence_critic/critic.py`.

## 7. BSA and IEA Separation
- `bsa_statutory_text`, `historical_iea_statutory_text`, `judicial_decision`, and `secondary_legal_commentary` are strictly separated via `document_type`, never merged without metadata, and `mappings.v1.json` remains unpopulated.

## 8. Retrieval Integration
- Preserves existing pgvector + FTS + RRF retrieval and `MAX_INITIAL_SUBQUERIES = 3` / `1` retry / `4` total calls; no live DB changes are applied.

## 9. Evidence Critic Integration
- `classify_passage_source_type()` and `evaluate_coverage()` distinguish statutory vs. judicial support and reject unverified-only passages (`unverified_passages_only`).

## 10. Evaluation Methodology
- `backend/eval/eval_bsa_corpus.v1.jsonl` provides 12 scaffolding queries across all 12 categories (`ground_truth_status: "scaffolding_official_corpus_unavailable"`), paired with `backend/eval/bsa_metrics.py` (`recall_at_k`, `precision_at_k`, `reciprocal_rank`, `ndcg_at_k`, `provenance_completeness`).

## 11. Performance Implications
- Offline ingestion runs outside the FastAPI request path; runtime request budgets (`25s` cooperative, `15s` Gemini, `5s` Supabase, `threads=1` FastEmbed) remain unchanged.

## 12. Known Limitations
- Authoritative BSA 2023 source text has not yet been acquired/verified into the repository; live BSA corpus retrieval cannot be claimed until an official source is ingested and human-verified.

## 13. Offline Ingestion Procedure
```bash
python -m src.bsa_ingest --input <source.txt> --metadata <source.meta.json> --dry-run --summary
python -m src.bsa_ingest --input <source.txt> --metadata <source.meta.json> --confirm-ingestion --summary
```

## 14. Production-Ingestion Authorization Requirements
- Production ingestion requires: (1) authenticated official source file + SHA-256 hash, (2) human-verified extraction (`verification_status == "human_verified"`), (3) explicit schema migration approval, and (4) explicit operator authorization.
