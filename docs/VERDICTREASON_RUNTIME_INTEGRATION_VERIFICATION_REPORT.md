# VerdictReason — Runtime Integration Verification Report

**Date:** `2026-12-21`
**Live Supabase Status:** `LIVE_SUPABASE_VERIFIED`
**Live Gemini Status:** `LIVE_GEMINI_VERIFIED`

- **Local FastAPI Startup & `/health`:** `200 {'status': 'ok', 'service': 'VerdictReason API'}` (`25.2 ms`).
- **Credentials Configuration (`backend/.env`, values not exposed):** `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `GEMINI_API_KEY` are configured (`True`).
- **Live Supabase Connectivity (`LIVE_SUPABASE_VERIFIED`, `806.6 ms`):**
  - `bail_judgment_chunks`: accessible (`256` rows, `18` columns including `id`, `case_id`, `case_title`, `court`, `region`, `date`, `crime_type`, `bail_type`, `bail_outcome`, `bail_cancellation_case`, `ipc_sections`, `bns_mapped_sections`, `bnss_mapped_sections`, `special_laws`, `prior_cases`, `chunk_text`, `embedding`, `fts`; sample `case_id`s `0038`, `0033`; sample `id`s `0038__chunk_0`, `0033__chunk_0`).
  - `bsa_statutory_chunks`: `accessible: false` (`PGRST205`: `Could not find the table 'public.bsa_statutory_chunks' in the schema cache`), confirming BSA SQL migrations remain `NOT_DEPLOYED`.
- **Live Gemini Connectivity (`LIVE_GEMINI_VERIFIED`, `1088.4 ms`):**
  - `gemini-2.5-flash` responded cleanly (`OK`).
- **Live API Endpoint Verification (`BypassSandbox: true`):**
  - `POST /api/retrieve` (`1028.6 ms`): `200`, `status="ok"`, `8` real judicial chunks returned (`0098__chunk_0`, `0009__chunk_0`, `0092__chunk_0`).
  - `POST /api/analyze` Mode A (`pure_judicial`, `3440.9 ms`): `200`, `status="ok"`, `6` retrieved cases, `3` grounded `cited_cases` (`Aslam Babalal Desai vs State Of Maharashtra`, `Shri Indrajeet Roy vs Republic Of India`, `Santosh Rawat vs State Of U.P.`), `thematic_summary` (`1672` chars), `guardrail_audit.removed_citations=[]`, `fallback_reason=null`.
  - `POST /api/analyze` Mode B (`pure_statutory`, `825.1 ms`): `200`, `status="abstained"`, `0` `cited_cases`, `no_match_message="Authoritative statutory material for the requested BSA/IEA provision is currently unavailable or pending legal verification; abstaining from statutory conclusions."`.
  - `POST /api/analyze` Mode C (`mixed`, `3886.1 ms`): `200`, `status="ok"`, `6` retrieved cases, `5` grounded `cited_cases`, `thematic_summary` (`1742` chars), `statutory_notice` includes `"Statutory Limitation: Verified statutory text for the referenced BSA/IEA provision is currently unavailable or pending legal verification; judicial bail reasoning below is grounded solely in retrieved judicial orders."`.
- **Sandbox Note:** Inside the network-isolated sandbox, outbound DNS fails (`ConnectError: [Errno 11001] getaddrinfo failed`); live verification above was executed in the networked host environment (`BypassSandbox: true`).
