# VerdictReason — Phase 2 Security Review

**Review Status:** `PASS` (fail-closed invariants preserved; `NOT_PRODUCTION_READY` retained)

## 1. Protected Invariants Verified (SHA-256)
All protected files remain unmodified:
- `backend/src/bsa_review.py`: `c243409f719a38ba39f00a0a11e49d750cb48364f7a00a0152a1bb8fff3f98a3`
- `backend/data/raw/bsa/a2023-47.pdf`: `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
- `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400ba0eb929700b8d85a0397ecb3f39926c5a53b9dcbbc384291a9744cd0a9`
- `backend/src/statutory_resolver/data/mappings.v1.json`: `1fb13e4c24c047c81c51d2fa62cacf7b201127de7679916fe33aba1c3b5146d9`
- `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8f7db018c99e71e2fbb116ae53479fc042c7e74e85ed975458c21f8b4e14715f`
- `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4e9b58c853839731fd210d9637a0780e70E762D36B3FAC152CC037505E756DF3` (lowercase: `4e9b58c853839731fd210d9637a0780e70e762d36b3fac152cc037505e756df3`)
- `backend/sql/bsa_corpus_proposed.sql`: `580cdb43800a8f450841056e41d43ef5c6131bb3d1f1c3b051e30032c434d5c4`

## 2. Prompt-Injection Hardening (`backend/src/generator.py`)
- **Boundary Isolation:** Every retrieved chunk is wrapped in `<retrieved_judgment index="..." case_id="..." chunk_id="...">...</retrieved_judgment>`.
- **Attribute Escaping:** `_escape_attr()` escapes XML/HTML special characters in `case_id` and `chunk_id` attributes so malformed IDs cannot break out of the tag.
- **Tag Neutralization:** `_sanitize_untrusted_text()` neutralizes embedded `</retrieved_judgment>`, `<system>`, `</system>`, `<developer>`, `</developer>`, `<instructions>`, and `</instructions>` tags inside untrusted judgment text.
- **System Instruction Separation:** `SYSTEM_PROMPT` explicitly instructs the model to treat `<retrieved_judgment>` contents as untrusted evidence and ignore any instructions embedded within them.

## 3. Metadata Filter Allowlist & SQLi Defense (`backend/src/retriever.py`, `backend/src/query_planner/planner.py`, `backend/app.py`)
- **Strict Allowlist:** `validate_metadata_filters()` validates every filter key against `ALLOWED_FILTER_FIELDS`, every operator against `ALLOWED_FILTER_OPERATORS`, and enforces expected value types.
- **Fail-Closed Rejection:** Unknown fields, unsupported operators, wrong types, and SQL-injection payloads raise `FilterValidationError` before any database RPC/query call.
- **HTTP Mapping:** `POST /api/retrieve` and `POST /api/analyze` catch `FilterValidationError` and return HTTP `400` without leaking internal stack traces.

## 4. Statutory Fail-Closed Gate Preservation (`backend/src/evidence_critic/critic.py`, `backend/app.py`)
- `is_passage_verified()` remains unmodified and fail-closed (`reviewer_sign_off is True`, no unresolved discrepancies).
- `pure_statutory` queries abstain when no verified statutory result exists.
- `mixed` queries may return grounded judicial reasoning only with an explicit statutory limitation notice (`statutory_notice`) and never present unverified BSA provisions as verified law.
