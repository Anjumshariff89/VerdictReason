-- PROPOSED ONLY (NOT EXECUTED ON LIVE SUPABASE)
-- Phase 3C: Separate statutory_corpus_chunks table preserving strict separation
-- from bail_judgment_chunks (judicial decisions).

CREATE TABLE IF NOT EXISTS statutory_corpus_chunks (
    chunk_id TEXT PRIMARY KEY,
    chunk_index INT NOT NULL,
    document_id TEXT NOT NULL,
    document_type TEXT NOT NULL CHECK (
        document_type IN (
            'bsa_statutory_text',
            'historical_iea_statutory_text',
            'judicial_decision',
            'secondary_legal_commentary'
        )
    ),
    act_name TEXT NOT NULL,
    act_abbreviation TEXT NOT NULL,
    section_number TEXT NOT NULL,
    section_title TEXT NOT NULL,
    parent_section_id TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_authority TEXT NOT NULL,
    publication_date TEXT NOT NULL,
    enactment_date TEXT NOT NULL,
    commencement_date TEXT NOT NULL,
    effective_date TEXT NOT NULL,
    source_version TEXT NOT NULL,
    source_hash TEXT NOT NULL,
    extraction_method TEXT NOT NULL CHECK (
        extraction_method IN ('native_pdf', 'html', 'ocr', 'manual_transcription', 'other')
    ),
    verification_status TEXT NOT NULL DEFAULT 'pending_review' CHECK (
        verification_status IN ('pending_review', 'human_verified', 'rejected')
    ),
    chunk_text TEXT NOT NULL,
    embedding VECTOR(384),
    fts TSVECTOR GENERATED ALWAYS AS (
        to_tsvector(
            'english',
            coalesce(section_title, '') || ' ' || coalesce(chunk_text, '')
        )
    ) STORED
);

CREATE INDEX IF NOT EXISTS idx_stat_chunks_embedding_hnsw
    ON statutory_corpus_chunks
    USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS idx_stat_chunks_fts_gin
    ON statutory_corpus_chunks
    USING gin (fts);

CREATE INDEX IF NOT EXISTS idx_stat_chunks_doc_type_verif
    ON statutory_corpus_chunks (document_type, verification_status, act_abbreviation, section_number);
