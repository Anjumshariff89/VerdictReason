# VerdictReason — BSA Runtime Gate Bypass Fix Report

**Production Status:** `NOT_PRODUCTION_READY`  
**Technical Fix Status:** `WORKING_AND_TESTED`  
**Full Backend Test Suite:** `161 passed in 20.21s` (`0` failed, `0` skipped)  
**BSA-Focused Test Suite:** `43 passed in 5.24s` (`0` failed, `0` skipped)

---

## 1. Root Cause Fixed

In `backend/src/evidence_critic/critic.py`, `is_passage_verified()` previously checked:

```python
if "reviewer_sign_off" in passage and passage.get("reviewer_sign_off") is not True:
    return False
```

This allowed a statutory passage (`bsa_statutory_text` or `historical_iea_statutory_text`) with `verification_status == "human_verified"` to pass `is_passage_verified()` when the `"reviewer_sign_off"` key was omitted. Additionally, `discrepancy_id` was only checked when equal to `"BSA-DISC-001"`.

---

## 2. Exact Code Changes

### `backend/src/evidence_critic/critic.py` (`is_passage_verified`)
- Replaced the conditional key-presence check with a strict fail-closed Boolean identity check:
  ```python
  if passage.get("reviewer_sign_off") is not True:
      return False
  ```
  Missing, `False`, `None`, `"true"`, `"True"`, `1`, and `0` all fail closed.
- Generalized `discrepancy_id` handling so **any** non-empty `discrepancy_id` (not only `"BSA-DISC-001"`) blocks statutory verification unless `passage.get("resolved") is True` and, if `discrepancy_status` is present, its lowercased trimmed value is `"resolved"`:
  ```python
  disc_id = passage.get("discrepancy_id")
  if disc_id is not None and str(disc_id).strip():
      if passage.get("resolved") is not True:
          return False
      disc_status = passage.get("discrepancy_status")
      if disc_status is not None and str(disc_status).strip().lower() != "resolved":
          return False
  ```
- Preserved all existing checks (`verification_status != "human_verified"`, `unresolved_discrepancies`, `discrepancy_records`, and `judicial_decision` pass-through).

### `backend/tests/test_bsa_corpus.py` (`test_source_aware_evidence_critic_separates_verified_statutory_vs_judicial`)
- Updated the `verified_stat` test fixture (`bsa_2023_official`, `bsa_2023_official_2`) to include `"reviewer_sign_off": True`, matching the hardened fail-closed contract without weakening any test assertions.

### `backend/tests/test_bsa_runtime_gate.py`
- Expanded `test_passage_gate_rejects_unverified_and_bsa_disc_001_statutory_passages()` to test both `bsa_statutory_text` and `historical_iea_statutory_text` against missing `reviewer_sign_off`, `False`, `None`, `"true"`, `"True"`, `1`, `0`, explicit `True`, multiple `discrepancy_id` values (`BSA-DISC-001`, `BSA-DISC-002`, `CUSTOM-DISC-99`), non-bool `resolved` values, and `discrepancy_status="open"` vs `"resolved"`.
- Added `test_api_retrieve_and_analyze_reject_missing_or_non_bool_signoff_and_other_discrepancies()` verifying `POST /api/retrieve` and `POST /api/analyze` drop statutory passages with missing `reviewer_sign_off`, integer `1` `reviewer_sign_off`, or unresolved `BSA-DISC-002` while preserving `judicial_decision` retrieval.

---

## 3. Test Verification Results

| Suite | Command | Result |
| --- | --- | --- |
| BSA-focused suite | `Set-Location backend; ..\.venv\Scripts\pytest.exe tests/test_bsa_runtime_gate.py tests/test_bsa_workspace.py tests/test_bsa_review.py tests/test_bsa_audit.py tests/test_bsa_corpus.py tests/test_bsa_evidence_intelligence.py -v` | **`43 passed in 5.24s`** (`0` failed, `0` skipped) |
| Full backend suite | `Set-Location backend; ..\.venv\Scripts\pytest.exe -q` | **`161 passed in 20.21s`** (`0` failed, `0` skipped) |

---

## 4. Protected Hashes, Diff Hygiene & Governance Invariants

- **`git diff --check`:** exited with code `0` (no whitespace or conflict-marker issues).
- **Protected SHA-256 Hashes (verified unchanged):**
  - `backend/data/raw/bsa/a2023-47.pdf`: `554b2b4ae3d9f09bf31e6e1ba2b2cb8a4e7f4f5ffd6f3156736752cbbce116d5`
  - `backend/data/processed/bsa_offline/bsa_2023_act47__as_on_2025-10-06.chunks.jsonl`: `81400ba0eb929700b8d85a0397ecb3f39926c5a53b9dcbbc384291a9744cd0a9`
  - `backend/src/statutory_resolver/data/mappings.v1.json`: `1fb13e4c24c047c81c51d2fa62cacf7b201127de7679916fe33aba1c3b5146d9`
  - `backend/data/processed/bsa_offline/BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `8f7db018c99e71e2fbb116ae53479fc042c7e74e85ed975458c21f8b4e14715f`
  - `backend/data/processed/bsa_offline/BSA_DISCREPANCY_REGISTER.json`: `4e9b58c853839731fd210d9637a0780e70e762d36b3fac152cc037505e756df3`
- **Governance Invariants:**
  - `BSA_PHASE_3C_5_REVIEW_WORKSPACE.json`: `172` entries, all `pending_review`, `0` with `sign_off == True`.
  - `BSA_DISCREPANCY_REGISTER.json`: `BSA-DISC-001` remains `awaiting_legal_confirmation` (`resolved: false`).

---

## 5. Remaining Findings / Blockers

1. **Qualified Human Legal Verification:** All 172 statutory/schedule entries and 184 corpus chunks remain `pending_review` without legal sign-off.
2. **Discrepancy Adjudication:** `BSA-DISC-001` (Section 143(2)) remains unresolved.
3. **Statutory Currency:** Post-`2025-10-06` official BSA currency remains `currency_unconfirmed`.
4. **Database Integration:** `statutory_corpus_chunks` remains un-migrated and un-ingested.

**Final Production Status:** `NOT_PRODUCTION_READY`
