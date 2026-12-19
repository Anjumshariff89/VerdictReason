# P0 Backend Modules: `statutory_resolver` & `auditor_gate`

## 1. Architecture & Data Flow
In `POST /api/analyze` (`backend/app.py`):
1. Raw user query is received without mutation.
2. `statutory_resolver` runs deterministically on the raw query (on error, falls back to `no_match` and logs the error code).
3. Existing hybrid Supabase retrieval runs unchanged and collects exact `retrieved_case_ids`.
4. Gemini Flash generates synthesis output (or returns a fallback payload on error/timeout).
5. `auditor_gate.audit(...)` validates and filters the output synchronously inside a single choke point (`finalize_response()`).
6. Internal `audit_log` (containing only reason codes, locations, and optional HMAC-SHA256 digests—never raw query or sentence text) is emitted to the server logger.
7. Only `audited_response` (`AnalyzeResponse`) is returned over HTTP.

## 2. Fixed `auditor_gate` Order of Operations
1. Parse + strict `AnalyzeResponse` schema validation (fail closed to safe fallback).
2. Citation filtering on structured `case_ids` / `retrieved_cases` against `retrieved_case_ids`.
3. Free-text citation check (strips sentences referencing ungrounded case titles/IDs).
4. Disallowed-content sentence stripping (`UNSUPPORTED_STATISTIC`, `ABSOLUTE_RULE`, `JUDGE_BIAS`).
5. Cascade cleanup (removes empty themes/groups, `DANGLING_REFERENCE` sentences, or falls back if summary becomes empty).
6. Deterministic `"Based on the cases retrieved..."` framing enforcement.
7. Mandatory canonical notice enforcement (`RESEARCH_AID_NOTICE` + exact `TRANSITION_NOTICE` if non-null).
8. Final Pydantic `AnalyzeResponse` re-validation before return.

## 3. Reason Codes & Canonical Constants
- Shared constants live in `backend/src/constants.py`:
  - `TRANSITION_NOTICE`
  - `RESEARCH_AID_NOTICE`
- Audit reason codes:
  - `UNGROUNDED_CASE_REFERENCE`
  - `UNSUPPORTED_STATISTIC`
  - `ABSOLUTE_RULE`
  - `JUDGE_BIAS`
  - `DANGLING_REFERENCE`
  - `SCHEMA_VALIDATION_FAILED`
  - `GEMINI_UNAVAILABLE`
  - `EMPTY_AFTER_SANITIZATION`
  - `AUDITOR_INTERNAL_ERROR`

## 4. Production Mapping Table Status & Procedure to Add Verified Mappings
> **Important:** The production mapping table at `backend/src/statutory_resolver/data/mappings.v1.json` is currently **empty (`entries: {}`) / unpopulated**. Detected statutory sections return `not_in_table` unless human-verified entries are supplied.

To add verified mappings:
1. Cite an authoritative official source (e.g., Gazette of India / BNS–BNSS comparative schedule) in `source_reference`.
2. Perform human legal verification of `old_provision_id`, `new_provision_ids`, `mapping_type` (`exact_match`, `modified`, `repealed`, `split`, `merged`), and `delta_notes`.
3. Set `verification_date` (ISO `YYYY-MM-DD`) and `verification_status: "human_verified"`.
4. Bump `data_version` and `last_updated` in `mappings.v1.json`.
5. Add unit tests covering forward and reverse resolution for the new entry.
6. Require PR review and approval before merging.
