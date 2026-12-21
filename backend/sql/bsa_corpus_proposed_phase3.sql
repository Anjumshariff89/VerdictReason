-- PROPOSED ONLY (NOT EXECUTED ON LIVE SUPABASE)
-- DEPLOYMENT_STATUS: NOT_DEPLOYED
-- Phase 3 Additive Migration: Strict DB-level constraints for verification_status,
-- Boolean reviewer_sign_off + provenance, 64-hex source_doc_hash, and page anchors.
-- Preserves backend/sql/bsa_corpus_proposed.sql unchanged.

ALTER TABLE statutory_corpus_chunks
    ADD COLUMN IF NOT EXISTS reviewer_sign_off BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS reviewer_identity TEXT,
    ADD COLUMN IF NOT EXISTS review_timestamp TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS source_doc_hash TEXT,
    ADD COLUMN IF NOT EXISTS page_start INT,
    ADD COLUMN IF NOT EXISTS page_end INT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_stat_verification_status_phase3'
          AND conrelid = 'statutory_corpus_chunks'::regclass
    ) THEN
        ALTER TABLE statutory_corpus_chunks
            ADD CONSTRAINT chk_stat_verification_status_phase3 CHECK (
                verification_status IN (
                    'pending_review',
                    'human_verified',
                    'rejected',
                    'discrepancy_found',
                    'awaiting_legal_confirmation'
                )
            );
    END IF;
END
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_stat_reviewer_sign_off_provenance'
          AND conrelid = 'statutory_corpus_chunks'::regclass
    ) THEN
        ALTER TABLE statutory_corpus_chunks
            ADD CONSTRAINT chk_stat_reviewer_sign_off_provenance CHECK (
                (reviewer_sign_off IS FALSE AND verification_status <> 'human_verified')
                OR (
                    reviewer_sign_off IS TRUE
                    AND verification_status = 'human_verified'
                    AND reviewer_identity IS NOT NULL
                    AND length(trim(reviewer_identity)) >= 2
                    AND review_timestamp IS NOT NULL
                )
            );
    END IF;
END
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_stat_source_doc_hash_hex64'
          AND conrelid = 'statutory_corpus_chunks'::regclass
    ) THEN
        ALTER TABLE statutory_corpus_chunks
            ADD CONSTRAINT chk_stat_source_doc_hash_hex64 CHECK (
                source_doc_hash IS NOT NULL
                AND source_doc_hash ~ '^[0-9a-fA-F]{64}$'
                AND source_hash ~ '^[0-9a-fA-F]{64}$'
            );
    END IF;
END
$$;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chk_stat_provenance_anchors'
          AND conrelid = 'statutory_corpus_chunks'::regclass
    ) THEN
        ALTER TABLE statutory_corpus_chunks
            ADD CONSTRAINT chk_stat_provenance_anchors CHECK (
                length(trim(document_id)) > 0
                AND length(trim(source_url)) > 0
                AND length(trim(source_authority)) > 0
                AND (page_start IS NULL OR page_start >= 1)
                AND (page_end IS NULL OR page_end >= COALESCE(page_start, 1))
            );
    END IF;
END
$$;
