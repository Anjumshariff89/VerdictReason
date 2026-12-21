# VerdictReason — Judicial Research Verification Report

**Date:** `2026-12-21`
**Status:** `JUDICIAL_RESEARCH_TECHNICALLY_VERIFIED`

- **Independent Operation:** Verified that `POST /api/analyze` and `POST /api/retrieve` execute judicial bail research over `bail_judgment_chunks` with `0` approved mappings in `mappings.v1.json` and `0` verified BSA passages.
- **Defects Discovered & Fixed:**
  1. `backend/src/schemas.py` (`RetrievedCase`): lacked `chunk_id`, `document_type`, `source_url`, `source_authority`, `page_start`, `page_end`, `source_hash`, `source_doc_hash`, `verification_status`, causing Pydantic v2 to strip chunk/provenance fields from API responses. Fixed by adding all optional provenance fields.
  2. `backend/app.py` (`/api/analyze`): single-subquery `filter_verified_statutory_results()` could drop unverified BSA passages to `0` without updating `retrieval["status"]` to `"no_match"` or returning a statutory abstention for `pure_statutory` queries. Fixed.
- **Verified Behaviors (`test_query_modes_and_separation.py`):** Normal judicial retrieval (`JUD_1`, `JUD_1__chunk_0` preserved), `no_match` on empty results, sanitized `503` on DB/retrieval failure, `fallback` on Gemini failure, and bounded 1-retry.
- **Live Networked Verification (`2026-12-21`):** `LIVE_SUPABASE_VERIFIED` (`bail_judgment_chunks`: `256` rows, `806.6 ms`), `LIVE_GEMINI_VERIFIED` (`gemini-2.5-flash`, `1088.4 ms`), live `POST /api/retrieve` (`200`, `8` results, `1028.6 ms`), and live `POST /api/analyze` Mode A (`200`, `status="ok"`, `6` retrieved cases, `3` `cited_cases`, `3440.9 ms`).
