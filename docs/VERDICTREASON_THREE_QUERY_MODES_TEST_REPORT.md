# VerdictReason — Three Query Modes Test Report

**Date:** `2026-12-21`
**Status:** `MIXED_QUERY_HANDLING_VERIFIED` (`JUDICIAL_RESEARCH_TECHNICALLY_VERIFIED`, `BSA_FAIL_CLOSED_VERIFIED`)

1. **Mode A (`pure_judicial`):** Classified via `classify_query_intent_mode()`, retrieves judicial judgments, preserves `case_id` + `chunk_id`, synthesizes grounded reasoning, strips fabricated citations, and succeeds with `0` BSA mappings.
2. **Mode B (`pure_statutory`):** Classified as `pure_statutory` (including explicit `65B`/`BSA`/`IEA`/`Evidence Act` queries), drops unverified BSA chunks, and returns `status="abstained"` with statutory verification notice (`no_match_message`).
3. **Mode C (`mixed`):** Classified as `mixed`, preserves grounded judicial citations, strips unverified BSA chunks, and appends `"Statutory Limitation: ..."` to `statutory_notice`.
- **Test File:** `backend/tests/test_query_modes_and_separation.py` (all tests passed within `210 passed in 19.73s`).
- **Live Networked Verification (`2026-12-21`):**
  - Mode A (`pure_judicial`): `200`, `3440.9 ms`, `status="ok"`, `6` retrieved, `3` `cited_cases`, `1672`-char `thematic_summary`.
  - Mode B (`pure_statutory`): `200`, `825.1 ms`, `status="abstained"`, `0` `cited_cases`, explicit statutory verification abstention notice.
  - Mode C (`mixed`): `200`, `3886.1 ms`, `status="ok"`, `6` retrieved, `5` `cited_cases`, `1742`-char `thematic_summary`, `statutory_notice` includes `"Statutory Limitation: ..."` notice.
